const scan = document.querySelector('[data-lot-scan]');
if (scan) scan.elements.lot_no.focus();

const bench = document.querySelector('[data-manual-bench]');
if (bench) {
  const { lot, open } = bench.dataset;
  let seq = Number(bench.dataset.seq);
  let checked = Number(bench.dataset.checked);
  const target = Number(bench.dataset.target);
  let started = performance.now();
  let pending = false;
  const actions = [...bench.querySelectorAll('[data-call], [data-flag]')];
  const flag = bench.querySelector('[data-defect]');
  const undo = bench.querySelector('[data-undo-dialog]');
  const error = bench.querySelector('[data-error]');
  const strip = bench.querySelector('[data-progress]');

  function syncControls() {
    for (const button of actions) button.disabled = pending || open !== 'yes' || checked >= target;
    bench.querySelector('[data-undo]').disabled = pending || open !== 'yes' || checked === 0;
  }

  async function commit(action, data) {
    if (pending) return;
    pending = true;
    syncControls();
    error.hidden = true;
    try {
      const response = await fetch(`/bench/lot/${lot}/${action}`, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(data),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Check your entry.');
      seq = result.next_seq;
      checked = result.checked;
      strip.textContent = `${checked} of ${target}, defects ${result.defects} of ${result.allowed} allowed`;
      bench.querySelector('[data-waiting]').textContent = `${result.waiting} in waiting tray`;
      started = performance.now();
    } catch (problem) {
      error.textContent = problem.message;
      error.hidden = false;
    } finally {
      pending = false;
      syncControls();
    }
  }

  const label = (call, defectType = '') => commit('piece', {
    seq,
    call,
    defect_type: defectType,
    seconds: (performance.now() - started) / 1000,
  });

  for (const button of bench.querySelectorAll('[data-call]')) {
    button.addEventListener('click', () => label(button.dataset.call));
  }
  bench.querySelector('[data-flag]').addEventListener('click', () => {
    flag.returnValue = '';
    flag.showModal();
  });
  flag.addEventListener('close', () => {
    if (flag.returnValue) label('defect', flag.returnValue);
  });
  bench.querySelector('[data-undo]').addEventListener('click', () => {
    undo.returnValue = '';
    undo.querySelector('form').reset();
    undo.showModal();
  });
  undo.addEventListener('close', () => {
    if (undo.returnValue === 'undo') commit('undo', { reason: undo.querySelector('input').value });
  });
  document.addEventListener('keydown', (event) => {
    if (event.code !== 'Space' || event.repeat || event.target.closest('button, input, select, textarea, a, summary') ||
        flag.open || undo.open || actions[0].disabled) return;
    event.preventDefault();
    label('okay');
  });
  syncControls();
  bench.dataset.ready = 'true';
}
