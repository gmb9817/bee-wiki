import printer from '../research/sticker-printer.json' with { type: 'json' };

const normalize = value => value.normalize('NFKC').toLowerCase().replace(/[^가-힣a-z0-9]/g, '');
const stickerAliases = new Map([['Barcode', ['바코드']], ['Fork and Knife', ['포크와 나이프']], ['Moai', ['모아이']]]);
const eggsByName = printer.eggs.flatMap(egg => [egg.name_en, ...egg.aliases]
  .map(name => ({ name: normalize(name), egg }))).sort((a, b) => b.name.length - a.name.length);
const rewards = [...new Set(printer.eggs.flatMap(egg => egg.odds.flatMap(row => row.rewards)))];

function eggsIn(text) {
  const ranges = [];
  const matches = new Set();
  for (const { name, egg } of eggsByName) {
    let start = text.indexOf(name);
    while (start >= 0) {
      const end = start + name.length;
      if (!ranges.some(range => start < range.end && end > range.start)) {
        ranges.push({ start, end });
        matches.add(egg);
      }
      start = text.indexOf(name, end);
    }
  }
  return [...matches];
}

function eggLink(egg) {
  return { title: `${egg.aliases[0]} 스티커 보상표`, path: `guides/sticker-printer/${egg.id}/index.html` };
}

export function stickerAnswer(question) {
  const text = normalize(question);
  if (!/스티커|스킨|프린터|sticker|printer|hiveskin/.test(text)) return null;
  if (/시세|가치|교환|거래|잠금|해금|멤버|가입|쿨타임|trade|value|unlock/.test(text)) return null;

  const eggs = eggsIn(text);
  const named = rewards.filter(name => [name, ...(stickerAliases.get(name) || [])]
    .some(alias => text.includes(normalize(alias))));
  if (named.length === 1) {
    const name = named[0];
    const odds = (eggs.length ? eggs : printer.eggs).map(egg => ({ egg, row: egg.odds.find(row => row.rewards.includes(name)) }));
    if (!eggs.length && !odds.some(({ row }) => row)) return null;
    const rows = (eggs.length ? odds : odds.filter(({ row }) => row)).sort((a, b) => Number(b.row?.percent || 0) - Number(a.row?.percent || 0));
    return {
      answer: `${name}의 스티커 프린터 확률이에요.\n${rows.map(({ egg, row }) => `${egg.aliases[0]} · ${row ? row.percent + '%' : '이 알의 보상 목록에 없음'}`).join('\n')}`,
      links: rows.map(({ egg }) => eggLink(egg))
    };
  }
  if (named.length || eggs.length !== 1 || !/어떤|뭐|무슨|목록|종류|보상|확률|나오|나와|얻|뽑|what|which|odds|reward|drop/.test(text)) return null;
  const [egg] = eggs;
  return {
    answer: `${egg.aliases[0]}을 스티커 프린터에 넣으면 아래 결과 중 하나가 나와요. 확률은 항목 하나당 기준이에요.\n${egg.odds.map(row => `${row.percent}% · ${row.rewards.join(', ')}`).join('\n')}${egg.note_ko ? '\n' + egg.note_ko : ''}`,
    links: [eggLink(egg)]
  };
}
