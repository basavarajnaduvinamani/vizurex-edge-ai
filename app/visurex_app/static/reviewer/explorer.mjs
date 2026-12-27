// Threshold explorer on Results (T-B11 B). Plain module, no inline script or style (CSP).
// The server renders the calibrated threshold's counts from results.json; this module adds a
// keyboard-friendly slider over the per-image scores in /results/explorer.json.

/** Counts at threshold t: a score above t is flagged (same rule as the scorer). */
export function countsAt(scores, t) {
  let good = 0, defect = 0, caught = 0, falseAlarms = 0;
  for (const [s, y] of scores) {
    if (y === 1) { defect++; if (s > t) caught++; } else { good++; if (s > t) falseAlarms++; }
  }
  return { good, defect, caught, falseAlarms,
    recall: defect ? caught / defect : 0, faRate: good ? falseAlarms / good : 0 };
}

/** Every threshold that changes a count (each distinct score), plus the calibrated one, ascending. */
export function positions(scores, calibrated) {
  const set = new Set(scores.map(([s]) => s));
  set.add(calibrated);
  const lo = Math.min(...set);
  // One step below the lowest score flags everything.
  return [Math.round((lo - 0.0001) * 1e6) / 1e6, ...[...set].sort((a, b) => a - b)];
}

export const pct = (x) => (x * 100).toFixed(1) + '%';
export const fmt = (t) => t.toFixed(4);

// The SVG namespace, read from the page's own <svg> so no URL literal ships in this file.
const svgNS = () => document.querySelector('svg.thx-plot').namespaceURI;
function el(name, attrs, parent) {
  const node = document.createElementNS(svgNS(), name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (parent) parent.append(node);
  return node;
}

function panel(root, data) {
  const { scores, threshold: tau } = data;
  const steps = positions(scores, tau);
  const home = steps.indexOf(tau);
  const range = root.querySelector('input[type=range]');
  const out = (name) => root.querySelector(`[data-o="${name}"]`);
  const state = root.querySelector('[data-o="state"]');
  const svg = root.querySelector('svg.thx-plot');
  const W = 1000, H = 132, L = 24, R = 976;
  const lo = steps[0], hi = steps[steps.length - 1];
  const x = (s) => L + (hi > lo ? (s - lo) / (hi - lo) : 0.5) * (R - L);
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.replaceChildren();
  el('text', { x: L, y: 18, class: 'rl' }, svg).textContent = 'Defective';
  el('text', { x: L, y: 76, class: 'rl' }, svg).textContent = 'Good';
  el('line', { x1: L, y1: 50, x2: R, y2: 50, class: 'base' }, svg);
  el('line', { x1: L, y1: 108, x2: R, y2: 108, class: 'base' }, svg);
  const cal = el('g', { class: 'cal' }, svg);
  el('line', { x1: x(tau), y1: 4, x2: x(tau), y2: 116, class: 'calline' }, cal);
  el('text', { x: x(tau), y: 128, class: 'cl', 'text-anchor': 'middle' }, cal).textContent = 'calibrated ' + fmt(tau);
  // Deterministic jitter so equal scores do not hide each other.
  const dots = scores.map(([s, y], i) => el('circle', {
    cx: x(s).toFixed(1), cy: (y === 1 ? 38 : 96) - ((i * 7919) % 17), r: 4, class: y === 1 ? 'd' : 'g',
  }, svg));
  const cur = el('line', { x1: 0, y1: 4, x2: 0, y2: 116, class: 'cur' }, svg);

  range.min = '0';
  range.max = String(steps.length - 1);
  range.step = '1';
  range.value = String(home);
  const render = () => {
    const t = steps[Number(range.value)];
    const c = countsAt(scores, t);
    out('t').textContent = fmt(t);
    out('caught').textContent = String(c.caught);
    out('recall').textContent = pct(c.recall);
    out('fa').textContent = String(c.falseAlarms);
    out('fa_rate').textContent = pct(c.faRate);
    const calibrated = Number(range.value) === home;
    state.textContent = calibrated ? 'Calibrated threshold, set on train-good images' : 'Post-hoc, for exploration';
    root.classList.toggle('posthoc', !calibrated);
    cur.setAttribute('x1', x(t).toFixed(1));
    cur.setAttribute('x2', x(t).toFixed(1));
    scores.forEach(([s], i) => dots[i].classList.toggle('on', s > t));
    range.setAttribute('aria-valuetext', `Threshold ${fmt(t)}${calibrated ? ' (calibrated)' : ' (post-hoc)'}: ` +
      `${c.caught} of ${c.defect} defects caught, ${c.falseAlarms} of ${c.good} good pieces flagged`);
  };
  range.addEventListener('input', render);
  root.querySelector('[data-reset]').addEventListener('click', () => { range.value = String(home); render(); range.focus(); });
  root.querySelector('.thx-ctl').hidden = false;
  svg.removeAttribute('hidden'); // SVG elements have no .hidden property
  render();
}

function tabs(section) {
  const buttons = [...section.querySelectorAll('[data-tab]')];
  const panels = [...section.querySelectorAll('.thx-panel')];
  if (buttons.length < 2) return;
  section.querySelector('.thx-tabs').hidden = false;
  const show = (ds, focus) => {
    buttons.forEach((b) => {
      const on = b.dataset.tab === ds;
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
      if (on && focus) b.focus();
    });
    panels.forEach((p) => { p.hidden = p.dataset.ds !== ds; });
  };
  buttons.forEach((b, i) => {
    b.addEventListener('click', () => show(b.dataset.tab));
    b.addEventListener('keydown', (e) => {
      const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (!d) return;
      e.preventDefault();
      show(buttons[(i + d + buttons.length) % buttons.length].dataset.tab, true);
    });
  });
  show(buttons[0].dataset.tab);
}

async function start() {
  const section = document.querySelector('[data-explorer]');
  if (!section) return;
  let data;
  try {
    const response = await fetch(section.dataset.explorer);
    if (!response.ok) throw Error(String(response.status));
    data = await response.json();
  } catch {
    return; // The calibrated numbers rendered by the server stay; no slider.
  }
  section.querySelectorAll('.thx-panel').forEach((root) => {
    if (data[root.dataset.ds]) panel(root, data[root.dataset.ds]);
  });
  tabs(section);
}

if (typeof document !== 'undefined') start();
