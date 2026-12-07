(() => {
  const normalize = value => value.normalize('NFKC').toLocaleLowerCase('ko').replace(/[^\p{L}\p{N}]+/gu, '');
  const layout = document.querySelector('.layout');
  const menu = document.querySelector('.mobile-menu');
  const sidebar = document.querySelector('#site-sidebar');

  function setMenu(open) {
    layout.classList.toggle('menu-open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.querySelector('span').textContent = open ? '메뉴 닫기' : '메뉴';
  }

  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') === 'false';
    setMenu(open);
    if (open) sidebar.querySelector('nav a').focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
      setMenu(false);
      menu.focus();
    }
  });

  for (const section of document.querySelectorAll('[data-directory]')) {
    const input = section.querySelector('[data-filter-text]');
    const select = section.querySelector('[data-filter-group]');
    const status = section.querySelector('[data-filter-status]');
    const groups = [...section.querySelectorAll('[data-list-group]')];
    const entries = [...section.querySelectorAll('[data-entry]')].map(element => ({
      element,
      haystack: normalize(element.dataset.entry + ' ' + element.textContent)
    }));

    function update() {
      const terms = input.value.trim().split(/\s+/u).map(normalize).filter(Boolean);
      let count = 0;
      for (const {element, haystack} of entries) {
        const visible = (!select?.value || element.dataset.group === select.value) &&
          terms.every(term => haystack.includes(term));
        element.hidden = !visible;
        if (visible) count++;
      }
      for (const group of groups) group.hidden = !group.querySelector('[data-entry]:not([hidden])');
      status.textContent = count ? String(count) + '개 항목' : '일치하는 항목이 없어. 검색어나 분류를 바꿔봐.';
    }

    input.disabled = false;
    if (select) select.disabled = false;
    input.addEventListener('input', update);
    select?.addEventListener('change', update);
    update();
  }

  const results = document.querySelector('[data-search-results]');
  if (!results) return;

  const parameters = new URLSearchParams(location.search);
  const query = (parameters.get('q') || '').slice(0, 180).trim();
  const key = normalize(query);
  const parts = query.split(/\s+/u).map(normalize).filter(Boolean);
  const search = document.querySelector('#site-query');
  const status = document.querySelector('[data-search-status]');
  const more = document.querySelector('[data-search-more]');
  search.value = query;

  if (!key) {
    status.textContent = '검색어를 입력해. 한글 별명과 영문 이름을 함께 찾을 수 있어.';
    return;
  }
  if (!Array.isArray(window.BEE_SEARCH_INDEX)) {
    status.textContent = '검색 자료를 불러오지 못했어. 페이지를 새로 열어봐.';
    return;
  }

  function matches(entry) {
    const names = [entry.title, entry.english, ...entry.aliases].filter(Boolean).map(normalize);
    if (names.includes(key)) return 100;
    if (names.some(name => name.startsWith(key))) return 75;
    if (names.some(name => name.includes(key))) return 55;
    const haystack = normalize(names.join(' ') + ' ' + entry.keywords);
    if (haystack.includes(key) || parts.every(term => haystack.includes(term))) return 20;
    return 0;
  }

  const found = window.BEE_SEARCH_INDEX.map(entry => ({entry, rank: matches(entry)}))
    .filter(result => result.rank).sort((left, right) => right.rank - left.rank ||
      Number(left.entry.archive) - Number(right.entry.archive) ||
      left.entry.title.localeCompare(right.entry.title, 'ko'));
  let cursor = 0;

  function showNext() {
    const batch = document.createDocumentFragment();
    for (const {entry} of found.slice(cursor, cursor + 30)) {
      const row = document.createElement('li');
      const link = document.createElement('a');
      const name = document.createElement('span');
      const category = document.createElement('small');
      link.href = '../' + entry.path;
      name.textContent = entry.title;
      if (entry.path.startsWith('bees/') && entry.english && entry.english !== entry.title) {
        const english = document.createElement('small');
        english.className = 'result-english';
        english.lang = 'en';
        english.textContent = entry.english;
        name.append(' ', english);
      }
      category.textContent = entry.section;
      link.append(name, category);
      row.append(link);
      batch.append(row);
    }
    results.append(batch);
    cursor = results.children.length;
    more.hidden = cursor >= found.length;
  }

  status.textContent = found.length
    ? '“' + query + '” · ' + found.length + '개 결과'
    : '“' + query + '”에 대한 결과가 없어. 다른 이름으로 찾아봐.';
  more.addEventListener('click', showNext);
  showNext();
})();
