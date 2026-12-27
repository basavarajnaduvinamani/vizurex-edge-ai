// Try it: switch samples and the heatmap without a reload. The server renders every
// sample's result (numbers come from results.json); this only shows the chosen one.
// Nothing large loads until "Run live" is clicked.
const work = document.querySelector('.work[data-sel]');
if (work) {
  const picks = [...document.querySelectorAll('.smp[data-id]')];
  const modes = [...document.querySelectorAll('.seg [data-mode]')];
  const img = document.getElementById('vimg');
  const foot = document.getElementById('vfoot');
  let sel = work.dataset.sel;
  let mode = work.dataset.mode;

  const render = () => {
    const pick = picks.find((p) => p.dataset.id === sel);
    picks.forEach((p) => {
      const on = p === pick;
      p.setAttribute('aria-checked', String(on));
      p.tabIndex = on ? 0 : -1;
    });
    document.querySelectorAll('[data-for]').forEach((el) => { el.hidden = el.dataset.for !== sel; });
    document.querySelectorAll('.strip .dot').forEach((d) => d.classList.toggle('on', d.dataset.id === sel));
    modes.forEach((m) => m.setAttribute('aria-pressed', String(m.dataset.mode === mode)));
    img.src = mode === 'heat' ? pick.dataset.heat : pick.dataset.img;
    const noun = work.dataset.noun || 'screw';
    const what = pick.dataset.label === 'Good' ? 'Good ' + noun + ' from the MVTec test set'
      : noun[0].toUpperCase() + noun.slice(1) + ' from the MVTec ' + pick.dataset.label.replace('Defective · ', '') + ' test folder';
    img.alt = what + (mode === 'heat' ? ', with heatmap' : '');
    foot.textContent = mode === 'heat' ? 'Heatmap on' : 'Original photo';
    work.dataset.sel = sel;
    const url = new URL(location.href);
    url.searchParams.set('sample', sel);
    if (mode === 'img') url.searchParams.set('view', 'img'); else url.searchParams.delete('view');
    history.replaceState(null, '', url);
  };
  const choose = (id, focus) => {
    sel = id;
    render();
    if (focus) picks.find((p) => p.dataset.id === id).focus();
  };

  picks.forEach((p, i) => {
    p.addEventListener('click', (e) => { e.preventDefault(); choose(p.dataset.id); });
    p.addEventListener('keydown', (e) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (e.key === ' ') { e.preventDefault(); choose(p.dataset.id); }
      if (!step) return;
      e.preventDefault();
      choose(picks[(i + step + picks.length) % picks.length].dataset.id, true);
    });
  });
  document.querySelectorAll('.strip .dot').forEach((d) => d.addEventListener('click', (e) => {
    e.preventDefault();
    choose(d.dataset.id);
  }));
  modes.forEach((m) => m.addEventListener('click', (e) => { e.preventDefault(); mode = m.dataset.mode; render(); }));
  modes.forEach((m) => m.addEventListener('keydown', (e) => {
    if (e.key === ' ') { e.preventDefault(); mode = m.dataset.mode; render(); }
  }));
}

// Optional live run. Loads onnxruntime-web and the encoder only after the click.
const live = document.querySelector('[data-live]');
if (live && work) {
  const button = live.querySelector('[data-live-run]');
  const bar = live.querySelector('[data-live-bar]');
  const status = live.querySelector('[data-live-status]');
  const say = (html) => { status.hidden = false; status.innerHTML = html; };
  const LIMIT_MS = 120000;
  const FAILED = 'Live run did not finish; showing the precomputed result.';

  async function download(url) {
    const response = await fetch(url);
    if (!response.ok || !response.body) throw Error('download failed');
    const total = Number(response.headers.get('content-length')) || 0;
    const reader = response.body.getReader();
    let got = 0;
    bar.hidden = false;
    if (!total) bar.removeAttribute('value');
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      got += value.length;
      if (total) bar.value = got / total;
    }
    bar.value = 1;
  }

  async function run(sampleId) {
    const response = await fetch('/static/demo-pack/manifest.json', { cache: 'no-store' });
    if (!response.ok) throw Error('no browser pack');
    const manifest = await response.json();
    const entry = Object.entries(manifest.views || {}).find(([, v]) => v.samples && v.samples[sampleId]);
    if (!entry) throw Error('the browser pack has no view for this sample');
    const [name, view] = entry;
    say('Downloading the encoder…');
    await download('/static/demo-pack/' + manifest.encoder);
    say('Running…');
    const { scoreSample } = await import('/static/scorer.mjs');
    const result = await scoreSample(manifest, view, view.samples[sampleId]);
    const posted = await fetch('/sample-score', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ ...result, model_sha256: manifest.model_sha256,
        recipe_version: view.version, view: name, sample: sampleId, stub: false }),
    });
    if (!posted.ok) throw Error('the server did not accept the score');
    return posted.json();
  }

  button.addEventListener('click', async () => {
    button.disabled = true;
    say('Loading the live model…');
    let timer;
    try {
      const advice = await Promise.race([
        run(work.dataset.sel),
        new Promise((_, reject) => { timer = setTimeout(() => reject(Error('timeout')), LIMIT_MS); }),
      ]);
      const labels = { looks_normal: 'Looks normal', look_here: 'Look here', retake: 'Retake', manual: 'Check by hand' };
      const text = document.createElement('b');
      text.textContent = labels[advice.kind] || advice.kind;
      say('Live result: ');
      status.append(text, ' · shown beside the precomputed result above.');
    } catch {
      say(FAILED);
    } finally {
      clearTimeout(timer);
      bar.hidden = true;
      button.disabled = false;
    }
  });
}
