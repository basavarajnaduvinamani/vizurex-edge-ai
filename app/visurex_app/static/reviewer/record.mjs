// T-B16 inspection record: the print button needs JavaScript, so it is shown only when it works.
for (const b of document.querySelectorAll('[data-print]')) {
  b.hidden = false;
  b.addEventListener('click', () => window.print());
}
