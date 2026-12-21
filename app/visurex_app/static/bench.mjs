import { playCue, wakeCues } from './sounds/advice.mjs';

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
  let advice = JSON.parse(bench.dataset.initialAdvice || 'null');
  const actions = [...bench.querySelectorAll('[data-call], [data-flag]')];
  const flag = bench.querySelector('[data-defect]');
  const undo = bench.querySelector('[data-undo-dialog]');
  const error = bench.querySelector('[data-error]');
  const strip = bench.querySelector('[data-progress]');
  const check = bench.querySelector('[data-plant-flag]');
  const capture = bench.querySelector('[data-camera-capture]');
  const picture = bench.querySelector('[data-plant-image]');
  const tag = bench.querySelector('[data-plant-tag]');
  const imageURL = (sha) => `/bench/lot/${lot}/image/${sha}`;
  const labels = { looks_normal: 'Looks normal', look_here: 'Look here', retake: 'Retake', manual: 'Check by hand' };
  const volume = Number(localStorage.getItem('visurex-bench-volume') || 0.18);

  function showAdvice() {
    const kind = advice?.hidden ? 'manual' : advice?.kind || 'manual';
    tag.dataset.kind = kind;
    tag.dataset.strength = advice?.strength || '';
    tag.querySelector('[data-advice-name]').textContent = labels[kind];
    tag.querySelector('[data-advice-reason]').textContent = advice?.hidden ? '' : advice?.reason || '';
    picture.hidden = !advice?.image;
    if (advice?.image) picture.src = imageURL(advice.image);
    bench.querySelector('[data-plant-guidance]').textContent = {
      check_fully: 'Check fully.', your_call_first: 'Your call first.',
    }[advice?.banner] || (!advice?.image ? advice?.reason || 'Check this piece by hand.' : '');
    if (capture) capture.textContent = kind === 'retake' ? 'Take another photo' : 'Capture this piece';
  }

  function syncControls() {
    for (const button of actions) button.disabled = pending || open !== 'yes' || checked >= target || advice?.kind === 'retake';
    if (capture) capture.disabled = pending || open !== 'yes' || checked >= target;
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
      if (action === 'advice') {
        advice = result;
        showAdvice();
        if (!advice.hidden) playCue(advice.kind, volume);
        return;
      }
      seq = result.next_seq;
      checked = result.checked;
      strip.textContent = `${checked} of ${target}, defects ${result.defects} of ${result.allowed} allowed`;
      bench.querySelector('[data-waiting]').textContent = `${result.waiting} in waiting tray`;
      started = performance.now();
      advice = null;
      showAdvice();
    } catch (problem) {
      error.textContent = problem.message;
      error.hidden = false;
    } finally {
      pending = false;
      syncControls();
    }
  }

  const label = (call, defectType = '', override = false) => commit('piece', {
    seq,
    call,
    defect_type: defectType,
    seconds: (performance.now() - started) / 1000,
    flag_override: override,
  });

  async function drawCrop(canvas, sha, marked) {
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    if (!sha) return;
    const response = await fetch(imageURL(sha));
    if (!response.ok) return;
    const image = await createImageBitmap(await response.blob());
    const side = Math.min(image.width, image.height) / 2;
    const spot = advice?.spot || { x: 0.5, y: 0.5 };
    const left = Math.min(image.width - side, Math.max(0, spot.x * image.width - side / 2));
    const top = Math.min(image.height - side, Math.max(0, spot.y * image.height - side / 2));
    ctx.drawImage(image, left, top, side, side, 0, 0, canvas.width, canvas.height);
    if (marked) {
      ctx.beginPath();
      ctx.strokeStyle = '#e8a33d';
      ctx.lineWidth = 4;
      ctx.arc((spot.x * image.width - left) * canvas.width / side,
        (spot.y * image.height - top) * canvas.height / side, 22, 0, 2 * Math.PI);
      ctx.stroke();
    }
    image.close();
  }

  function openFlag() {
    check.querySelector('[data-flag-okay]').textContent = 'Okay';
    check.showModal();
    drawCrop(check.querySelector('[data-flag-photo]'), advice.image, true).catch(() => {});
    drawCrop(check.querySelector('[data-flag-reference]'), advice.reference, false).catch(() => {});
  }
  const showDefects = () => {
    flag.returnValue = '';
    flag.showModal();
  };

  for (const button of bench.querySelectorAll('[data-call]')) {
    button.addEventListener('click', () => {
      if (advice?.kind === 'look_here' && !advice.hidden) openFlag();
      else label(button.dataset.call);
    });
  }
  bench.querySelector('[data-flag]').addEventListener('click', () => {
    if (advice?.kind === 'look_here' && !advice.hidden) openFlag();
    else showDefects();
  });
  check.querySelector('[data-flag-defect]').addEventListener('click', () => { check.close(); showDefects(); });
  check.querySelector('[data-flag-okay]').addEventListener('click', (event) => {
    if (event.target.textContent === 'Okay') event.target.textContent = 'Confirm override';
    else { check.close(); label('okay', '', true); }
  });
  check.querySelector('[data-flag-unsure]').addEventListener('click', () => { check.close(); label('unsure'); });
  check.querySelector('[data-flag-close]').addEventListener('click', () => check.close());
  capture?.addEventListener('click', () => {
    wakeCues();
    commit('advice', { seq, jig: bench.querySelector('[data-jig]').value });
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
        flag.open || undo.open || check.open || pending || open !== 'yes' || checked >= target) return;
    event.preventDefault();
    if (['look_here','retake'].includes(advice?.kind) && !advice.hidden) {
      wakeCues();
      playCue('retake', volume);
      error.textContent = advice.kind === 'look_here' ? 'Check the circled spot first.' : 'Take the photo again.';
      error.hidden = false;
      return;
    }
    if (advice?.pass_cue) label('glanced');
    else if (!advice || advice.kind === 'manual') label('okay');
    else {
      error.textContent = 'Record your inspection first.';
      error.hidden = false;
    }
  });
  showAdvice();
  syncControls();
  bench.dataset.ready = 'true';
}
