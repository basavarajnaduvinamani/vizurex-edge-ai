// T-B16 reviewer tools: the trust-ladder simulator (Evidence) and the lot-sampling planner (/sampling).
// Pure maths first (shared with the node tests, mirrored in visurex_app/reviewer/sampling.py), then the
// page binding. Both tools also work without JavaScript: their forms are plain GET requests that the
// server answers with the same numbers.

/** ln Gamma (Lanczos, g = 7), for the binomial coefficients in log space. */
function lgamma(x) {
  const c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
    -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (x < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * x)) - lgamma(1 - x);
  x -= 1;
  let a = c[0];
  const t = x + 7.5;
  for (let i = 1; i < 9; i++) a += c[i] / (x + i);
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
}

/** P(X <= k), X ~ Binomial(n, p): an exact sum of the binomial terms (log space against overflow). */
export function binomCdf(k, n, p) {
  if (k < 0) return 0;
  if (k >= n || p <= 0) return 1;
  if (p >= 1) return 0;
  const lp = Math.log(p), lq = Math.log1p(-p), ln = lgamma(n + 1);
  let s = 0;
  for (let x = 0; x <= k; x++) s += Math.exp(ln - lgamma(x + 1) - lgamma(n - x + 1) + x * lp + (n - x) * lq);
  return Math.min(1, s);
}

export const observedRate = (p, r, f) => p * r + (1 - p) * f;
/** Inspector reviews every VisureX flag: false alarms cleared, misses escape unseen (T-B18). */
export const observedRateReviewed = (p, r) => p * r;
export const acceptProbability = (p, n, ac) => binomCdf(ac, n, p);

/** Trust-ladder simulator: defects of defects caught and 0 of good flagged on one held-out test. */
export function trustLadder(p, r, f, defects = 29, good = 59) {
  const pieces = p > 0 ? defects / p : Infinity;
  const passDefects = r ** defects;
  const passGood = (1 - f) ** good;
  const joint = passDefects * passGood;
  return { pieces, goodSeen: p > 0 ? pieces * (1 - p) : Infinity, passDefects, passGood, joint, attempts: joint > 0 ? 1 / joint : Infinity };
}

/** One line under the pass chance, only below 1% (same rule as ladder_takeaway in routes/reviewer.py). */
export function ladderTakeaway(joint, r, f, measured = []) {
  if (!(joint < 0.01)) return '';
  const near = measured.some(([a, b]) => Math.abs(r - a) < 0.0006 && Math.abs(f - b) < 0.0006);
  return `${near ? 'At today\u2019s measured bounds' : 'At these rates'}, a check would not reach Assisting yet; it first needs a higher catch rate or fewer false alarms. The bar is strict on purpose.`;
}

/** Table I + Table II-A lookup with arrows followed (table: the JSON the server embeds from sampling.py). */
export function lotPlan(table, lot, aql) {
  const row = table.table_i.find(([lo, hi]) => lot >= lo && (hi === null || lot <= hi));
  if (!row) return null;
  const code = row[2];
  let i = table.letters.indexOf(code);
  const col = table.aqls.indexOf(aql);
  if (col < 0) return null;
  let cell = table.rows[table.letters[i]].cells[col];
  const arrow = typeof cell === 'string' ? cell : '';
  while (typeof cell === 'string') {
    i += cell === 'down' ? 1 : -1;
    cell = table.rows[table.letters[i]].cells[col];
  }
  const letter = table.letters[i];
  let n = table.rows[letter].n;
  const full = n >= lot;
  if (full) n = lot;
  return { code, letter, n, ac: cell[0], re: cell[1], arrow, full, lot };
}

/** OC curve points [[p, P_accept]], x from 0 to top (r and f: catch and false-alarm rate of the look). */
export function ocPoints(n, ac, r = 1, f = 0, top = null, steps = 60) {
  let t = top;
  if (t == null) {
    t = 0.01;
    while (acceptProbability(t, n, ac) > 0.01 && t < 1) t = Math.min(1, t * 1.25);
  }
  return Array.from({ length: steps + 1 }, (_, i) => [t * i / steps, acceptProbability(observedRate(t * i / steps, r, f), n, ac)]);
}

// ---- formatting (the same rules as the server, visurex_app/routes/reviewer.py fmt_*) ----
export function pct(x, digits = 1) {
  if (!Number.isFinite(x)) return '—';
  if (x > 0 && x < 0.001) return '< 0.1%';
  return `${(x * 100).toFixed(digits)}%`;
}
export function count(x) {
  if (!Number.isFinite(x)) return 'never';
  return Math.ceil(x - 1e-9).toLocaleString('en-GB');
}
export function times(x) {
  if (!Number.isFinite(x)) return 'never passes';
  if (x >= 1e6) return 'over a million';
  return x < 10 ? x.toFixed(1) : Math.round(x).toLocaleString('en-GB');
}

// ---- page binding ----
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

function bindLadder(root) {
  const form = root.querySelector('form');
  const out = (k) => root.querySelector(`[data-out="${k}"]`);
  const defects = Number(root.dataset.defects), good = Number(root.dataset.good);
  const measured = (root.dataset.measured || '').split(';').filter(Boolean).map((x) => x.split(',').map(Number));
  const pairs = ['p', 'r', 'f'].map((k) => [k, form.querySelector(`input[type=range][name=${k}]`), form.querySelector(`input[type=number][data-for=${k}]`)]);
  const read = () => Object.fromEntries(pairs.map(([k, range]) => [k, Number(range.value) / 100]));
  const show = () => {
    const { p, r, f } = read();
    const t = trustLadder(p, r, f, defects, good);
    out('pieces').textContent = count(t.pieces);
    out('good_seen').textContent = count(t.goodSeen);
    out('pass_defects').textContent = pct(t.passDefects);
    out('pass_good').textContent = pct(t.passGood);
    out('joint').textContent = pct(t.joint);
    out('attempts').textContent = times(t.attempts);
    const tk = out('takeaway');
    if (tk) {
      const text = ladderTakeaway(t.joint, r, f, measured);
      tk.textContent = text;
      tk.hidden = !text;
    }
    const url = new URL(location.href);
    for (const [k, range] of pairs) url.searchParams.set(k, range.value);
    history.replaceState(null, '', url.pathname + url.search + '#sim');
  };
  for (const [, range, box] of pairs) {
    range.addEventListener('input', () => { box.value = range.value; show(); });
    box.addEventListener('input', () => {
      const v = Number(box.value);
      if (box.value === '' || !Number.isFinite(v)) return;
      range.value = String(clamp(v, Number(range.min), Number(range.max)));
      show();
    });
  }
  form.addEventListener('submit', (e) => { e.preventDefault(); show(); });
}

function drawOC(svg, plan, bounds) {
  const [W, H, L, R, T, B] = (svg.dataset.box || '640,300,56,16,16,44').split(',').map(Number);
  const perfect = ocPoints(plan.n, plan.ac);
  const top = perfect[perfect.length - 1][0];
  const seen = ocPoints(plan.n, plan.ac, bounds.r, bounds.f, top);
  const review = ocPoints(plan.n, plan.ac, bounds.r, 0, top);
  const X = (p) => L + (p / top) * (W - L - R), Y = (a) => T + (1 - a) * (H - T - B);
  const path = (pts) => pts.map(([p, a], i) => `${i ? 'L' : 'M'}${X(p).toFixed(1)},${Y(a).toFixed(1)}`).join('');
  svg.querySelector('[data-curve=perfect]').setAttribute('d', path(perfect));
  svg.querySelector('[data-curve=seen]').setAttribute('d', path(seen));
  svg.querySelector('[data-curve=review]').setAttribute('d', path(review));
  // The server drew five tick labels; move and relabel them (no new SVG nodes needed).
  const ticks = [...svg.querySelectorAll('[data-xticks] text')];
  for (let i = 0; i <= 4 && i < ticks.length; i++) {
    const p = (top * i) / 4;
    const t = ticks[i];
    t.setAttribute('x', X(p).toFixed(1)); t.setAttribute('y', String(H - B + 20));
    t.setAttribute('text-anchor', i === 0 ? 'start' : i === 4 ? 'end' : 'middle');
    t.textContent = pct(p);
  }
  svg.setAttribute('aria-label', `Operating characteristic of n ${plan.n}, Ac ${plan.ac}: probability of accepting a lot against its defect rate; perfect inspection, every VisureX flag counted as a reject (catch rate ${pct(bounds.r)}, false-alarm rate ${pct(bounds.f)}), and VisureX flags reviewed by the inspector (false alarms cleared, misses escape).`);
}

function bindSampling(root) {
  const table = JSON.parse(root.querySelector('script[data-table]').textContent);
  const form = root.querySelector('form');
  const lotBox = form.querySelector('[name=lot]'), aqlBox = form.querySelector('[name=aql]');
  const boundBoxes = [...form.querySelectorAll('[name=bounds]')];
  const out = (k) => root.querySelector(`[data-out="${k}"]`);
  const svgs = [...root.querySelectorAll('svg[data-oc]')];
  const show = () => {
    const lot = Math.floor(Number(lotBox.value));
    const plan = lot >= 2 ? lotPlan(table, lot, aqlBox.value) : null;
    root.querySelector('[data-plan]').hidden = !plan;
    root.querySelector('[data-plan-error]').hidden = Boolean(plan);
    if (!plan) return;
    const chosen = boundBoxes.find((b) => b.checked) || boundBoxes[0];
    const bounds = { r: Number(chosen.dataset.r), f: Number(chosen.dataset.f), name: chosen.dataset.name };
    out('code').textContent = plan.code;
    out('n').textContent = String(plan.n);
    out('ac').textContent = String(plan.ac);
    out('re').textContent = String(plan.re);
    out('arrow').textContent = plan.arrow ? `Arrow in Table II-A (${plan.arrow === 'down' ? 'down' : 'up'}): the plan of code letter ${plan.letter} is used.` : 'Read straight from Table II-A.';
    out('full').hidden = !plan.full;
    out('bounds').textContent = bounds.name;
    const aql = Number(aqlBox.value) / 100;
    out('good_lot').textContent = pct(acceptProbability(observedRate(0, bounds.r, bounds.f), plan.n, plan.ac));
    out('aql_perfect').textContent = pct(acceptProbability(aql, plan.n, plan.ac));
    out('aql_seen').textContent = pct(acceptProbability(observedRate(aql, bounds.r, bounds.f), plan.n, plan.ac));
    out('good_lot_review').textContent = pct(acceptProbability(observedRateReviewed(0, bounds.r), plan.n, plan.ac));
    out('aql_review').textContent = pct(acceptProbability(observedRateReviewed(aql, bounds.r), plan.n, plan.ac));
    out('aql_shown').textContent = aqlBox.value + '%';
    for (const svg of svgs) drawOC(svg, plan, bounds);
    for (const row of root.querySelectorAll('[data-tl] tr[data-letter]')) {
      row.toggleAttribute('data-on', row.dataset.letter === plan.letter);
      // Highlight the cell in use: column of the chosen AQL (cells after Code and n).
      [...row.cells].forEach((td, i) => td.classList.toggle('cur', row.dataset.letter === plan.letter && i === 2 + table.aqls.indexOf(aqlBox.value)));
    }
    for (const row of root.querySelectorAll('[data-ti] tr[data-letter]')) row.toggleAttribute('data-on', row.dataset.letter === plan.code);
    const url = new URL(location.href);
    url.searchParams.set('lot', String(lot)); url.searchParams.set('aql', aqlBox.value); url.searchParams.set('bounds', chosen.value);
    history.replaceState(null, '', url.pathname + url.search);
  };
  form.addEventListener('input', show);
  form.addEventListener('change', show);
  form.addEventListener('submit', (e) => { e.preventDefault(); show(); });
}

if (typeof document !== 'undefined') {
  document.querySelectorAll('[data-ladder-sim]').forEach(bindLadder);
  document.querySelectorAll('[data-sampling]').forEach(bindSampling);
}
