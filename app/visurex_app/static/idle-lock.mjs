const switchForm = document.querySelector('[data-switch]');
if (switchForm) {
  let lock;
  const resetLock = () => {
    clearTimeout(lock);
    lock = setTimeout(() => switchForm.requestSubmit(), 180_000);
  };
  for (const event of ['pointerdown', 'keydown', 'focusin']) {
    document.addEventListener(event, resetLock, { passive: true });
  }
  resetLock();
}

for (const form of document.querySelectorAll('[data-pin-form]')) {
  const field = form.elements.pin;
  form.addEventListener('click', (event) => {
    const digit = event.target.dataset.digit;
    if (digit === undefined) return;
    if (digit === 'Clear') field.value = '';
    else if (field.value.length < field.maxLength) field.value += digit;
  });
  form.closest('details')?.addEventListener('toggle', (event) => {
    if (event.target.open) field.focus();
  });
}
