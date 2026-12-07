(() => {
  const form = document.querySelector('[data-wiki-ask]');
  if (!form) return;

  const input = form.elements.q;
  const button = form.querySelector('button');
  const result = form.parentElement.querySelector('.wiki-ask-result');
  const answer = result.querySelector('[data-wiki-answer]');
  const links = result.querySelector('[data-wiki-links]');
  const search = result.querySelector('[data-wiki-search]');
  const endpoint = form.dataset.wikiAsk;
  const errors = {
    question_length: '질문을 2~300자로 입력해 주세요.',
    rate_limit: '질문을 잠깐 쉬었다가 다시 보내 주세요.',
    ai_limit: '지금은 AI 사용 한도에 도달했어요. 위키에서 직접 검색할 수 있어요.'
  };

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (button.disabled) return;
    const question = input.value.trim();
    result.hidden = false;
    links.replaceChildren();
    links.hidden = true;
    search.href = `${form.getAttribute('action')}?q=${encodeURIComponent(question)}`;
    search.hidden = true;

    if (question.length < 2 || !endpoint) {
      answer.textContent = question.length < 2 ? errors.question_length : '질문 기능을 준비 중이에요.';
      search.hidden = question.length < 2;
      return;
    }

    answer.textContent = '관련 위키 문서를 찾고 있어요…';
    button.disabled = true;
    try {
      const response = await fetch(endpoint, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }), signal: AbortSignal.timeout(30000)
      });
      const data = await response.json();
      if (!response.ok || typeof data.answer !== 'string' || !Array.isArray(data.links)) {
        answer.textContent = errors[data.error] || '답변을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
      } else {
        answer.textContent = data.answer;
        for (const row of data.links) {
          if (typeof row?.title !== 'string' || typeof row.path !== 'string' || !/^(?:[a-z0-9-]+\/)+index\.html$/.test(row.path)) continue;
          const item = document.createElement('li');
          const link = document.createElement('a');
          link.href = row.path;
          link.textContent = row.title;
          item.append(link);
          links.append(item);
        }
        links.hidden = !links.childElementCount;
      }
    } catch {
      answer.textContent = '답변을 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
    } finally {
      button.disabled = false;
      search.hidden = !links.hidden;
    }
  });
})();
