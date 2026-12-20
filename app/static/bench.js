document.querySelectorAll('[data-print]').forEach(button => button.addEventListener('click', () => window.print()));
document.querySelector('#lot-scan')?.addEventListener('submit', event => {
  event.preventDefault();
  location.href = '/bench/' + encodeURIComponent(document.querySelector('#lot-code').value.trim());
});

const flag = document.querySelector('#flag-open');
const dialog = document.querySelector('#flag-dialog');
flag?.addEventListener('click', () => dialog.showModal());
dialog?.addEventListener('close', () => flag?.focus());
const okay = document.querySelector('#okay-first');
const confirmation = document.querySelector('#okay-confirm');
okay?.addEventListener('click', () => {
  okay.hidden = true;
  confirmation.hidden = false;
  confirmation.querySelector('button').focus();
  setTimeout(() => {
    confirmation.hidden = true;
    okay.hidden = false;
  }, 4000);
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

const capture = document.querySelector('#browser-capture');
const photo = document.querySelector('.bench-photo[data-source="Browser advice"]');
if (photo) {
  const saved = JSON.parse(sessionStorage.getItem('visurex-bench-photo') || 'null');
  if (saved?.key === photo.dataset.photoKey) {
    photo.querySelector('img').src = saved.photo;
    photo.querySelector('figcaption').textContent = 'Camera photo';
    const circle = photo.querySelector('.photo-circle');
    if (circle && saved.spot) {
      circle.style.left = saved.spot[0] + '%';
      circle.style.top = saved.spot[1] + '%';
    }
  }
}
capture?.addEventListener('submit', async event => {
  event.preventDefault();
  const file = capture.querySelector('input[type=file]').files[0];
  if (!file) return;
  const progress = document.querySelector('#browser-status');
  const button = capture.querySelector('button');
  button.disabled = true;
  progress.textContent = 'Checking the photo in this browser…';
  try {
    const {checkPhoto} = await import('/static/scoring.mjs');
    const result = await checkPhoto(file);
    sessionStorage.setItem('visurex-bench-photo',JSON.stringify({...result,key:capture.dataset.photoKey}));
    capture.elements.tag.value = result.tag;
    capture.elements.source.value = 'Browser advice';
  } catch {
    capture.elements.tag.value = '';
    capture.elements.source.value = 'Sample verdict';
  }
  capture.submit();
});
