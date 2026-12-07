import { DurableObject } from 'cloudflare:workers';

const WIKI_ORIGIN = 'https://bee-swarm-simulator.fandom.com';
const MIRROR_ORIGIN = 'https://beeswarmsimulatorwiki.com';
const INDEX_KEY = 'mirror-catalogue-v1';
export const WEB_SEARCH_DAILY_LIMIT = 30;
const SEARCH_TERMS = new Map([['odds', 'probability'], ['oddsrate', 'probability'], ['chance', 'probability'], ['chances', 'probability'], ['rewards', 'reward'], ['drops', 'drop'], ['stickers', 'sticker'], ['eggs', 'egg']]);
const STOP = new Set(['the', 'is', 'are', 'for', 'what', 'which', 'from', 'how', 'does', 'of', 'in', 'and', 'with', 'wiki', 'roblox']);
const POSITIVE_TTL = 7 * 24 * 60 * 60 * 1000;
const EMPTY_TTL = 6 * 60 * 60 * 1000;
const ERROR_TTL = 5 * 60 * 1000;

function searchTerms(query) {
  const tokens = query.normalize('NFKC').toLowerCase().replace(/\bbee swarm simulator\b/g, '').match(/[a-z0-9]+(?:'[a-z]+)?/g) || [];
  return [...new Set(tokens.filter(word => !STOP.has(word)).map(word => SEARCH_TERMS.get(word) || word))].slice(0, 8);
}

function cleanWiki(line) {
  return line.replace(/<!--[^]*?-->/g, '')
    .replace(/\[\[(?:File|Category):[^\]]+\]\]/gi, '')
    .replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g, (_, title, label) => label || title)
    .replace(/{{(?:Color|Item|Bee)\|([^{}|]+)}}/gi, '$1')
    .replace(/<[^>]{1,220}>|'{2,}|^\s*[|=*!]+\s*|\s*[=|]+\s*$/g, '').trim();
}

function excerpts(content, terms) {
  const lines = content.split('\n').slice(0, 1400).map(line => cleanWiki(line.slice(0, 1800)))
    .filter(line => line.length > 12 && !/^(?:\|?\s*(?:image\d*|alt\d*|caption|title\d*|gallery)\s*=|\[\[|{{|}})/i.test(line));
  const scored = lines.map((line, index) => ({ index, score: terms.reduce((score, term) => score + Number(line.toLowerCase().includes(term)), 0) }));
  const selected = new Set([0, 1]);
  for (const { index, score } of scored.sort((a, b) => b.score - a.score).slice(0, 8)) {
    if (!score) break;
    selected.add(index);
    if (index > 0) selected.add(index - 1);
    if (index + 1 < lines.length) selected.add(index + 1);
  }
  return [...selected].sort((a, b) => a - b).map(index => lines[index] || '').filter(Boolean)
    .map(line => line.slice(0, 280)).join('\n').slice(0, 1550);
}

async function getPage(url, accept) {
  const response = await fetch(url, {
    headers: { 'User-Agent': 'BeeWiki/1.0 (https://bee-wiki.kro.kr/)', 'Accept': accept },
    signal: AbortSignal.timeout(5500), redirect: 'manual'
  });
  if (!response.ok) throw new Error('source_unavailable');
  return response;
}

async function boundedText(response, limit) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let body = '';
  let size = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        throw new Error('source_too_large');
      }
      body += decoder.decode(value, { stream: true });
    }
    return body + decoder.decode();
  } finally {
    reader.releaseLock();
  }
}

async function searchFandom(terms) {
  const url = new URL('/api.php', WIKI_ORIGIN);
  url.search = new URLSearchParams({
    action: 'query', generator: 'search', gsrnamespace: '0', gsrlimit: '2', gsrsearch: terms.join(' '),
    prop: 'revisions', rvprop: 'content', rvslots: 'main', format: 'json', formatversion: '2'
  }).toString();
  const response = await getPage(url, 'application/json');
  const data = JSON.parse(await boundedText(response, 450000));
  if (data.error) throw new Error('web_search_unavailable');
  return (data.query?.pages || []).sort((a, b) => a.index - b.index).flatMap(page => {
    const content = page.revisions?.[0]?.slots?.main?.content;
    if (typeof page.title !== 'string' || typeof content !== 'string') return [];
    const text = excerpts(content, terms);
    if (!text) return [];
    return [{ title: page.title, text, url: `${WIKI_ORIGIN}/wiki/${encodeURIComponent(page.title.replace(/ /g, '_'))}` }];
  });
}

async function mirrorArticle(slug, terms) {
  const url = `${MIRROR_ORIGIN}/wiki/${slug}/`;
  const response = await getPage(url, 'text/html');
  let heading = '';
  let description = '';
  const lines = [];
  let pending = '';
  const transformed = new HTMLRewriter()
    .on('meta[name="description"]', { element(element) { description = element.getAttribute('content') || ''; } })
    .on('article[data-pagefind-body] h1', { text(part) { heading += part.text; } })
    .on('article[data-pagefind-body]', { text(part) {
      if (lines.length >= 550) return;
      pending += part.text;
      if (part.lastInTextNode) {
        if (pending.trim()) lines.push(pending.trim());
        pending = '';
      }
    } }).transform(response);
  await boundedText(transformed, 450000);
  const title = heading.trim() || slug.replaceAll('-', ' ');
  const text = [description, excerpts(lines.join('\n'), terms)].filter(Boolean).join('\n').slice(0, 1700);
  return text && { title, text, url };
}

export class WikiWebSearch extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.pending = new Map();
    this.pendingCatalogue = null;
    this.sql.exec('CREATE TABLE IF NOT EXISTS search_cache (key TEXT PRIMARY KEY, expires INTEGER NOT NULL, data TEXT NOT NULL)');
    this.sql.exec('CREATE TABLE IF NOT EXISTS search_daily (id INTEGER PRIMARY KEY, day TEXT NOT NULL, count INTEGER NOT NULL)');
  }

  async search(query) {
    const terms = searchTerms(query);
    if (terms.length < 2) return { status: 'empty', documents: [] };
    const key = `v3 ${[...terms].sort().join(' ')}`;
    const now = Date.now();
    const cached = this.sql.exec('SELECT data FROM search_cache WHERE key = ? AND expires > ?', key, now).toArray()[0];
    if (cached) return { ...JSON.parse(cached.data), cached: true };
    if (this.pending.has(key)) return this.pending.get(key);

    const day = new Date(now).toISOString().slice(0, 10);
    const used = this.sql.exec('SELECT count FROM search_daily WHERE id = 1 AND day = ?', day).toArray()[0]?.count || 0;
    if (used >= WEB_SEARCH_DAILY_LIMIT) return { status: 'limit', documents: [] };
    this.sql.exec('INSERT OR REPLACE INTO search_daily VALUES (1, ?, ?)', day, used + 1);
    this.sql.exec('DELETE FROM search_cache WHERE expires <= ?', now);

    const result = this.lookup(terms).then(documents => this.save(key, documents.length ? 'ok' : 'empty', documents),
      () => this.save(key, 'unavailable', []))
      .finally(() => this.pending.delete(key));
    this.pending.set(key, result);
    return result;
  }

  async catalogue() {
    const cached = this.sql.exec('SELECT data FROM search_cache WHERE key = ? AND expires > ?', INDEX_KEY, Date.now()).toArray()[0];
    if (cached) return JSON.parse(cached.data);
    if (!this.pendingCatalogue) {
      this.pendingCatalogue = (async () => {
        const response = await getPage(`${MIRROR_ORIGIN}/sitemap.xml`, 'application/xml,text/xml');
        const sitemap = await boundedText(response, 220000);
        const slugs = [...sitemap.matchAll(/<loc>https:\/\/beeswarmsimulatorwiki\.com\/wiki\/([a-z0-9-]+)\/<\/loc>/g)].map(match => match[1]);
        if (!slugs.length) throw new Error('web_catalogue_empty');
        this.sql.exec('INSERT OR REPLACE INTO search_cache VALUES (?, ?, ?)', INDEX_KEY, Date.now() + EMPTY_TTL, JSON.stringify(slugs));
        return slugs;
      })().finally(() => { this.pendingCatalogue = null; });
    }
    return this.pendingCatalogue;
  }

  async lookup(terms) {
    try {
      const documents = await searchFandom(terms);
      if (documents.length) return documents;
    } catch {
      // The independent wiki catalogue also covers public game reference pages.
    }
    const slugs = await this.catalogue();
    const highest = slugs.map(slug => {
      const words = slug.split('-');
      const overlap = words.filter(word => terms.includes(word)).length;
      return { slug, score: overlap * 4 - words.length, overlap };
    }).filter(item => item.overlap >= 2).sort((a, b) => b.score - a.score).slice(0, 2);
    const articles = await Promise.allSettled(highest.map(item => mirrorArticle(item.slug, terms)));
    return articles.flatMap(article => article.status === 'fulfilled' && article.value ? [article.value] : []);
  }

  save(key, status, documents) {
    const ttl = status === 'ok' ? POSITIVE_TTL : status === 'empty' ? EMPTY_TTL : ERROR_TTL;
    const result = { status, documents };
    this.sql.exec('INSERT OR REPLACE INTO search_cache VALUES (?, ?, ?)', key, Date.now() + ttl, JSON.stringify(result));
    return result;
  }
}
