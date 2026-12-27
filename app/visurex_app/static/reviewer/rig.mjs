// Plays the planned-rig illustration once on "Play sequence" (CSS animations do the work).
const rig = document.querySelector('.rig');
const button = document.getElementById('replay');
let timer;
if (rig && button) {
  button.addEventListener('click', () => {
    rig.classList.remove('play');
    void rig.offsetWidth;
    rig.classList.add('play');
    button.setAttribute('aria-pressed', 'true');
    clearTimeout(timer);
    timer = setTimeout(() => { rig.classList.remove('play'); button.setAttribute('aria-pressed', 'false'); }, 14000 * 0.96);
  });
}
