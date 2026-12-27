// T-B18 phone nav: when the tour links overflow the bar, scroll the current page's link into view and
// fade the edge that has more links behind it (data-more="start|end|both"). No effect when they fit.
const nav = document.querySelector('header.top nav.main');
if (nav) {
  const mark = () => {
    const max = nav.scrollWidth - nav.clientWidth;
    if (max <= 1) { nav.removeAttribute('data-more'); return; }
    const start = nav.scrollLeft > 1, end = nav.scrollLeft < max - 1;
    nav.setAttribute('data-more', start && end ? 'both' : start ? 'start' : 'end');
  };
  const cur = nav.querySelector('[aria-current]');
  if (cur && nav.scrollWidth > nav.clientWidth) {
    const left = cur.offsetLeft - (nav.clientWidth - cur.offsetWidth) / 2;
    nav.scrollLeft = Math.max(0, left);
  }
  mark();
  nav.addEventListener('scroll', mark, { passive: true });
  addEventListener('resize', mark);
}

// T-B19 print: lazy images below the fold would print as empty boxes, so load every one before printing.
const eager = () => {
  for (const img of document.querySelectorAll('img[loading="lazy"]')) img.loading = 'eager';
};
addEventListener('beforeprint', eager);
matchMedia('print').addEventListener?.('change', (e) => { if (e.matches) eager(); });
