(() => {
  const form = document.querySelector('[data-wiki-ask]');
  if (!form) return;

  const input = form.elements.q;
  const button = form.querySelector('button');
  const result = form.parentElement.querySelector('.wiki-ask-result');
  const answer = result.querySelector('[data-wiki-answer]');
  const links = result.querySelector('[data-wiki-links]');
  const search = result.querySelector('[data-wiki-search]');
  const quota = form.parentElement.querySelector('[data-wiki-quota]');
  const progress = result.querySelector('[data-wiki-progress]');
  const bar = progress.querySelector('progress');
  const stageLabel = progress.querySelector('[data-wiki-stage]');
  const percent = progress.querySelector('[data-wiki-percent]');
  const endpoint = form.dataset.wikiAsk;
  const stages = {
    connecting: [10, '질문을 보내고 있어요'],
    retrieving: [30, '관련 위키 문서를 찾고 있어요'],
    generating: [65, '근거를 바탕으로 답변을 작성하고 있어요'],
    'searching-web': [74, '위키에 빠진 내용을 외부 위키에서 찾고 있어요'],
    'synthesizing-web': [84, '검색한 자료와 위키 내용을 확인하고 있어요'],
    finalizing: [90, '답변과 참고 문서를 정리하고 있어요'],
    complete: [100, '답변 완료']
  };
  const errors = {
    question_length: '질문을 2~300자로 입력해 주세요.',
    rate_limit: '질문을 잠깐 쉬었다가 다시 보내 주세요.',
    ai_limit: '지금은 AI 사용 한도에 도달했어요. 위키에서 직접 검색할 수 있어요.'
  };

  let shownUsage;

  function showUsage(usage) {
    if (!Number.isFinite(usage?.remaining) || !Number.isFinite(usage.limit)) return;
    if (shownUsage && (shownUsage.day > usage.day ||
      (shownUsage.day === usage.day && shownUsage.remaining < usage.remaining))) return;
    shownUsage = usage;
    quota.textContent = `약 ${usage.remaining.toLocaleString('ko-KR')} / ${usage.limit.toLocaleString('ko-KR')} 뉴런`;
  }

  async function refreshUsage() {
    try {
      if (!endpoint) throw new Error('endpoint');
      const response = await fetch(new URL('usage', endpoint), { signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error('usage');
      showUsage((await response.json()).usage);
    } catch {
      if (!shownUsage) quota.textContent = '확인 불가';
    }
  }

  function updateProgress(stage) {
    if (!Object.hasOwn(stages, stage)) return;
    const [value, label] = stages[stage];
    progress.hidden = false;
    bar.value = value;
    stageLabel.textContent = label;
    percent.textContent = `${value}%`;
  }

  async function readAnswer(response) {
    if (!response.headers.get('Content-Type')?.includes('application/x-ndjson') || !response.body) return response.json();
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = '';
    let data;
    try {
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        const lines = (buffer + value).split('\n');
        buffer = lines.pop();
        for (const line of lines) {
          if (!line) continue;
          const event = JSON.parse(line);
          if (event.stage) updateProgress(event.stage);
          if (event.result) data = event.result;
        }
      }
    } finally {
      reader.releaseLock();
    }
    if (!data) throw new Error('response_incomplete');
    return data;
  }

  refreshUsage();

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    const question = input.value.trim();
    result.hidden = false;
    progress.hidden = true;
    answer.textContent = '';
    links.replaceChildren();
    links.hidden = true;
    search.href = `${form.getAttribute('action')}?q=${encodeURIComponent(question)}`;
    search.hidden = true;

    if (question.length < 2 || !endpoint) {
      answer.textContent = question.length < 2 ? errors.question_length : '질문 기능을 준비 중이에요.';
      search.hidden = question.length < 2;
      return;
    }

    updateProgress('connecting');
    button.disabled = true;
    try {
      const response = await fetch(endpoint, {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/x-ndjson' },
        body: JSON.stringify({ question }), signal: AbortSignal.timeout(30000)
      });
      const data = await readAnswer(response);
      if (!response.ok || typeof data.answer !== 'string' || !Array.isArray(data.links)) {
        progress.hidden = true;
        answer.textContent = errors[data.error] || '답변을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
      } else {
        updateProgress('complete');
        showUsage(data.usage);
        answer.textContent = data.answer;
        if (!data.links.length && data.webSearch === 'limit') answer.textContent += '\n오늘의 외부 위키 검색 한도에 도달했어요.';
        if (!data.links.length && data.webSearch === 'unavailable') answer.textContent += '\n외부 위키 검색을 잠시 사용할 수 없어요.';
        for (const row of data.links) {
          if (typeof row?.title !== 'string') continue;
          const validLocal = typeof row.path === 'string' && /^(?:[a-z0-9-]+\/)+index\.html$/.test(row.path);
          const validWeb = typeof row.url === 'string' && /^https:\/\/(?:bee-swarm-simulator\.fandom\.com|beeswarmsimulatorwiki\.com)\/wiki\/[a-z0-9_%.'()!~*,-]+\/?$/i.test(row.url);
          if (!validLocal && !validWeb) continue;
          const item = document.createElement('li');
          const link = document.createElement('a');
          link.href = validLocal ? row.path : row.url;
          link.textContent = validWeb ? `${row.title} · 외부 위키` : row.title;
          if (validWeb) link.rel = 'noreferrer';
          item.append(link);
          links.append(item);
        }
        links.hidden = !links.childElementCount;
      }
    } catch {
      progress.hidden = true;
      answer.textContent = '답변을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
    } finally {
      button.disabled = false;
      search.hidden = !links.hidden;
    }
  });
})();
