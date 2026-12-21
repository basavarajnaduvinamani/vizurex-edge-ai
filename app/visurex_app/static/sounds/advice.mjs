// Short synthetic cues generated in WebAudio.
let context;

export function wakeCues() {
  try {
    context ||= new AudioContext();
    if (context.state === 'suspended') context.resume().catch(() => {});
  } catch {
    // Advice remains readable on devices without audio.
  }
}

export function playCue(kind, volume = 0.18) {
  if (!context || context.state !== 'running' || volume <= 0) return;
  const notes = {
    looks_normal: [[550, 0, 0.055]],
    look_here: [[422, 0, 0.09], [610, 0.11, 0.11]],
    retake: [[170, 0, 0.14]],
  }[kind] || [];
  for (const [hz, delay, length] of notes) {
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    const start = context.currentTime + delay;
    oscillator.type = kind === 'retake' ? 'triangle' : 'sine';
    oscillator.frequency.value = hz;
    gain.gain.setValueAtTime(volume * 0.25, start);
    gain.gain.exponentialRampToValueAtTime(0.001, start + length);
    oscillator.connect(gain).connect(context.destination);
    oscillator.start(start);
    oscillator.stop(start + length);
  }
}
