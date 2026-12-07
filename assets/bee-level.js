(() => {
  const form = document.querySelector('[data-level-calculator]');
  if (!form) return;

  // Keep fractional bond as hundredths, including at levels above 20.
  const levels = form.dataset.bond.split(',').map(value => BigInt(value) * 100n);
  const baseBond = BigInt(form.dataset.treatBond);
  const shopPrice = BigInt(form.dataset.shopPrice);
  const maxLevel = levels.length + 1;
  const formatter = new Intl.NumberFormat('ko-KR');
  const result = document.querySelector('#level-result');
  const status = document.querySelector('#level-status');
  const progress = form.elements.namedItem('progress');
  const current = form.elements.namedItem('current');
  const target = form.elements.namedItem('target');
  const bee = form.elements.namedItem('bee');
  const bonus = form.elements.namedItem('bonus');
  const progressNote = document.querySelector('#level-progress-note');
  const feeds = [...form.querySelectorAll('[data-feed]')].map(row => ({
    id: row.dataset.feed,
    name: row.dataset.name,
    bond: BigInt(row.dataset.unitBond),
    input: row.querySelector('input'),
    unit: row.querySelector('[data-feed-unit]'),
    favorite: row.querySelector('[data-favorite-label]'),
    output: row.querySelector('[data-feed-gain]')
  }));
  const outputs = Object.fromEntries([...result.querySelectorAll('[data-result]')].map(el => [el.dataset.result, el]));

  function formatBond(value) {
    const whole = formatter.format(value / 100n);
    const fraction = String(value % 100n).padStart(2, '0').replace(/0+$/, '');
    return fraction ? whole + '.' + fraction : whole;
  }

  function quantity(value, label, decimal = false) {
    value = value.trim();
    if (!value) return 0n;
    const pattern = decimal ? /^(\d+|\d{1,3}(?:,\d{3})+)(?:\.(\d{1,2}))?$/ : /^(\d+|\d{1,3}(?:,\d{3})+)$/;
    const match = value.match(pattern);
    if (!match) throw new Error(decimal ? label + '은 0 이상 소수점 둘째 자리까지 입력할 수 있습니다.' : label + ' 수량은 0 이상의 정수여야 합니다.');
    const whole = BigInt(match[1].replaceAll(',', ''));
    return decimal ? whole * 100n + BigInt((match[2] || '').padEnd(2, '0')) : whole;
  }

  function calculate() {
    const from = Number(current.value);
    const to = Number(target.value);
    const percentage = BigInt(bonus.value);
    const favorite = bee.selectedOptions[0]?.dataset.favorite;
    progress.disabled = from === maxLevel;
    progressNote.textContent = from === maxLevel
      ? '최대 레벨이며, 간식으로 얻는 유대감만 계산됩니다.'
      : `벌 정보가 A / ${formatBond(levels[from - 1])}로 표시되면 왼쪽 값 A를 입력합니다.`;
    for (const feed of feeds) {
      const isFavorite = favorite === feed.id;
      feed.unitBond = feed.bond * percentage * (isFavorite ? 2n : 1n);
      feed.unit.textContent = ` · +${formatBond(feed.unitBond)}`;
      feed.favorite.hidden = !isFavorite;
    }

    try {
      if (to < from) throw new Error('목표 레벨은 현재 레벨 이상이어야 합니다.');
      const earned = from < maxLevel ? quantity(progress.value, '현재 유대감', true) : 0n;
      if (from < maxLevel && earned >= levels[from - 1]) {
        throw new Error(`현재 레벨에서 쌓은 유대감은 ${formatBond(levels[from - 1])} 미만이어야 합니다.`);
      }
      const gains = feeds.map(feed => quantity(feed.input.value, feed.name) * feed.unitBond);
      const gained = gains.reduce((sum, value) => sum + value, 0n);
      feeds.forEach((feed, index) => { feed.output.textContent = formatBond(gains[index]); });

      let predicted = from;
      let levelProgress = earned + gained;
      while (predicted < maxLevel && levelProgress >= levels[predicted - 1]) {
        levelProgress -= levels[predicted - 1];
        predicted++;
      }
      const targetBond = levels.slice(from - 1, to - 1).reduce((sum, step) => sum + step, 0n);
      const targetLeft = targetBond > earned + gained ? targetBond - earned - gained : 0n;
      const ordinary = baseBond * percentage;
      const extra = (targetLeft + ordinary - 1n) / ordinary;

      outputs.gain.textContent = formatBond(gained);
      outputs.level.textContent = predicted + '레벨';
      outputs.progress.textContent = predicted === maxLevel ? '최대 레벨' : `${formatBond(levelProgress)} / ${formatBond(levels[predicted - 1])}`;
      outputs.next.textContent = predicted === maxLevel ? '—' : formatBond(levels[predicted - 1] - levelProgress);
      outputs.target.textContent = targetLeft === 0n ? '도달' : formatBond(targetLeft);
      outputs.treats.textContent = formatter.format(extra);
      outputs.honey.textContent = formatter.format(extra * shopPrice);
      status.textContent = '';
      result.hidden = false;
    } catch (error) {
      for (const feed of feeds) feed.output.textContent = '—';
      status.textContent = error.message;
      result.hidden = true;
    }
  }

  form.addEventListener('submit', event => { event.preventDefault(); });
  form.addEventListener('input', event => {
    if (event.target === current && Number(current.value) > Number(target.value)) target.value = current.value;
    calculate();
  });
  calculate();
})();
