document.querySelectorAll('[data-print]').forEach(button => button.addEventListener('click', () => window.print()));
document.querySelector('#lot-scan')?.addEventListener('submit', event => {
  event.preventDefault();
  location.href = '/bench/' + encodeURIComponent(document.querySelector('#lot-code').value.trim());
});
const flag = document.querySelector('#flag-open');
const dialog = document.querySelector('#flag-dialog');
flag?.addEventListener('click', () => dialog.showModal());
dialog?.addEventListener('close', () => flag?.focus());
for (const prefix of ['', 'flag-']) {
  const okay = document.getElementById(prefix+'okay-first');
  const confirmation = document.getElementById(prefix+'okay-confirm');
  okay?.addEventListener('click', () => {
  okay.hidden = true;
  confirmation.hidden = false;
  confirmation.querySelector('button').focus();
  setTimeout(() => {
    confirmation.hidden = true;
    okay.hidden = false;
  }, 4000);
  });
}
document.querySelectorAll('[data-row-link]').forEach(row => {
  row.addEventListener('click', event => {
    if (!event.target.closest('a, button, input') && !getSelection()?.toString()) {
      row.querySelector('a')?.click();
    }
  });
});
document.addEventListener('keydown', event => {
  const actions = document.querySelector('.bench-actions');
  if (!actions || dialog?.open || event.code !== 'Space' ||
      event.target.closest('button,input,select,textarea,a')) return;
  const tag = actions.dataset.tag;
  if (tag === 'Look here' || tag === 'Retake' || tag === 'Manual') {
    event.preventDefault();
    document.querySelector('#pedal-message').textContent =
      tag === 'Look here' ? 'Check the circled spot first.' :
      tag === 'Retake' ? 'Take the photo again.' : 'Record your inspection first.';
    return;
  }
  const forms = [...actions.querySelectorAll('form')];
  const form = forms.find(item => tag === 'Looks normal' ?
    item.querySelector('[value="Glanced: no issue"]') : item.action.includes('/action/capture/') && !item.id);
  if (form) {
    event.preventDefault();
    form.requestSubmit();
  }
});
