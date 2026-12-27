// Try it (T-B15): what htmx swaps leave out. Page title per task, focus after a swap, the piece picker as a
// radio group with a roving tabindex, and on a phone the verdict scrolled into view after a piece is picked.
// The flow works without this file; every control is a plain link.
const PHONE = window.matchMedia('(max-width: 760px)');
const CALM = window.matchMedia('(prefers-reduced-motion: reduce)');
let last = null; // what started the swap: { kind: 'decide' | 'pick' | 'toggle' | 'nav', key }

function radios() {
  return [...document.querySelectorAll('.picks[role=radiogroup] [role=radio]')];
}

function rove() {
  const all = radios();
  if (!all.length) return;
  const on = all.find((r) => r.getAttribute('aria-checked') === 'true') || all[0];
  all.forEach((r) => r.setAttribute('tabindex', r === on ? '0' : '-1'));
}

function retitle() {
  const flow = document.getElementById('flow');
  if (flow?.dataset.title) document.title = flow.dataset.title;
}

function trigger(elt) {
  if (elt.closest('.acts')) return { kind: 'decide' };
  if (elt.closest('.picks')) return { kind: 'pick', key: elt.closest('[data-id]')?.dataset.id };
  if (elt.closest('.seg[role=group]')) return { kind: 'toggle', key: elt.textContent.trim() };
  return { kind: 'nav' };
}

function focusAfterSwap() {
  const t = last || { kind: 'nav' };
  last = null;
  let target = null;
  if (t.kind === 'decide') {
    target = document.querySelector('[data-truth]:not([data-truth=hidden])');
  } else if (t.kind === 'pick') {
    target = document.querySelector(`.picks [data-id="${t.key}"]`);
  } else if (t.kind === 'toggle') {
    target = [...document.querySelectorAll('.seg[role=group] [role=button]')].find((b) => b.textContent.trim() === t.key);
  }
  target = target || document.getElementById('step-h');
  if (!target) return;
  if (target.tabIndex < 0 && !target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
  target.focus({ preventScroll: t.kind !== 'nav' && t.kind !== 'decide' });
  if (t.kind === 'pick' && PHONE.matches) {
    // Phone: the verdict sits under the picker; bring it into view so the pick visibly did something.
    document.querySelector('.res .verdict')?.scrollIntoView({ block: 'start', behavior: CALM.matches ? 'auto' : 'smooth' });
  }
}

document.addEventListener('htmx:beforeRequest', (event) => {
  if (event.target.closest?.('#flow')) last = trigger(event.detail.elt || event.target);
});
document.addEventListener('htmx:afterSettle', () => {
  retitle();
  rove();
  focusAfterSwap();
});
document.addEventListener('keydown', (event) => {
  const radio = event.target.closest?.('.picks[role=radiogroup] [role=radio]');
  if (!radio) return;
  const all = radios();
  const i = all.indexOf(radio);
  const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
  if (step) {
    event.preventDefault();
    const next = all[(i + step + all.length) % all.length];
    all.forEach((r) => r.setAttribute('tabindex', r === next ? '0' : '-1'));
    next.focus();
    next.click();
  } else if (event.key === 'Home' || event.key === 'End') {
    event.preventDefault();
    const next = event.key === 'Home' ? all[0] : all[all.length - 1];
    next.focus();
    next.click();
  } else if (event.key === ' ') {
    event.preventDefault();
    radio.click();
  }
});
rove();
