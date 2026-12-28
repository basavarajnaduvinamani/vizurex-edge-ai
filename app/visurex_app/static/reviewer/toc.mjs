// T-B18 Results: the in-page table of contents marks the section in view (aria-current="location") and,
// on a phone, keeps that chip scrolled into view in the chip row. Links work without this script.
const toc = document.querySelector('nav.toc');
if (toc && 'IntersectionObserver' in window) {
  const links = [...toc.querySelectorAll('a[href^="#"]')];
  const byId = new Map(links.map((a) => [a.getAttribute('href').slice(1), a]));
  const targets = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
  const row = toc.querySelector('ol');
  let current = null;
  const mark = (id) => {
    if (id === current) return;
    current = id;
    for (const [key, a] of byId) a.toggleAttribute('aria-current', key === id);
    const a = byId.get(id);
    if (a && a.hasAttribute('aria-current')) a.setAttribute('aria-current', 'location');
    if (a && row.scrollWidth > row.clientWidth) {
      row.scrollTo({ left: Math.max(0, a.offsetLeft - 20), behavior: 'smooth' });
    }
  };
  const seen = new Map();
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) seen.set(e.target.id, e.isIntersecting ? e.boundingClientRect.top : null);
    // The first section (in page order) that is on screen is the current one.
    const first = targets.find((t) => seen.get(t.id) != null);
    if (first) mark(first.id);
  }, { rootMargin: '-80px 0px -55% 0px' });
  targets.forEach((t) => io.observe(t));
  // A link to a section inside a closed <details> (e.g. #visa-table) opens it.
  const openFor = () => {
    const el = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (el && el.tagName === 'DETAILS') el.open = true;
  };
  addEventListener('hashchange', openFor);
  openFor();
}
