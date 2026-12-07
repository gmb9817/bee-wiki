(() => {
  const form = document.querySelector('[data-level-calculator]');
  if (!form) return;

  const levels = form.dataset.bond.split(',').map(value => BigInt(value));
  const baseBond = BigInt(form.dataset.treatBond);
  const shopPrice = BigInt(form.dataset.shopPrice);
  const maxLevel = levels.length + 1;
  const formatter = new Intl.NumberFormat('ko-KR');
  const result = document.querySelector('#level-result');
  const status = document.querySelector('#level-status');
  const progress = form.elements.namedItem('progress');
  const current = form.elements.namedItem('current');
  const target = form.elements.namedItem('target');
  const progressNote = document.querySelector('#level-progress-note');

  function quantity(name) {
    const input = form.elements.namedItem(name);
    const value = input.value.trim();
    if (value === '') return 0n;
    if (!/^(\d+|\d{1,3}(,\d{3})+)$/.test(value)) {
      throw new Error(name === 'progress' ? '현재 유대감은 0 이상의 정수로 입력해.' : '보유 간식은 0 이상의 정수로 입력해.');
    }
    return BigInt(value.replaceAll(',', ''));
  }

  function setProgressNote() {
    const level = Number(current.value);
    progressNote.textContent = level === maxLevel
      ? '최대 레벨에서는 추가 유대감이 필요 없어.'
      : `벌 정보에 A / ${formatter.format(levels[level - 1])}로 보이면 왼쪽 값 A를 입력해.`;
    progress.disabled = level === maxLevel;
  }

  function showResult(values) {
    for (const [name, value] of Object.entries(values)) {
      result.querySelector(`[data-result="${name}"]`).textContent = formatter.format(value);
    }
    result.hidden = false;
  }

  function calculate() {
    try {
      const from = Number(current.value);
      const to = Number(target.value);
      const bees = BigInt(form.elements.namedItem('bees').value);
      const percentage = BigInt(form.elements.namedItem('bonus').value);
      const owned = quantity('owned');
      const earned = from < maxLevel ? quantity('progress') : 0n;
      if (to < from) throw new Error('목표 레벨을 현재 레벨 이상으로 골라.');
      if (from < to && earned >= levels[from - 1]) {
        throw new Error(`현재 유대감은 ${formatter.format(levels[from - 1])} 미만으로 입력해. 다음 레벨에 도달했다면 현재 레벨을 올려서 계산해.`);
      }

      const totalBond = levels.slice(from - 1, to - 1).reduce((sum, step) => sum + step, 0n);
      const remaining = totalBond > earned ? totalBond - earned : 0n;
      const divisor = baseBond * percentage;
      const treatsPerBee = (remaining * 100n + divisor - 1n) / divisor;
      const treats = treatsPerBee * bees;
      const buy = treats > owned ? treats - owned : 0n;
      showResult({bond: remaining, perBee: treatsPerBee, treats, buy, honey: buy * shopPrice});
      status.textContent = from === to ? '이미 목표 레벨에 도달했어.' : '';
    } catch (error) {
      result.hidden = true;
      status.textContent = error.message;
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    calculate();
  });
  current.addEventListener('change', () => {
    if (Number(current.value) > Number(target.value)) target.value = current.value;
    setProgressNote();
  });
  setProgressNote();
  calculate();
})();
