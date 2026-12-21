// Mirrors scoring/tags.py and uses the same fixture cases in CI.
export function tagFor(raw, recipe, part, { blind = false, shadow = false } = {}) {
  const hidden = blind || shadow;
  const banner = part.critical ? 'check_fully' : blind ? 'your_call_first' : null;
  const make = (kind, strength, reason, pass_cue = false) =>
    ({ kind, strength, banner, hidden, reason, pass_cue });
  if (!raw.quality.ok) return make('retake', null, raw.quality.reason || 'Take the photo again.');
  if (!Number.isFinite(raw.score)) return make('manual', null, raw.quality.reason || 'Check by hand.');
  if (raw.score >= recipe.likely_threshold) return make('look_here', 'likely', 'Check the marked area.');
  if (raw.score >= recipe.threshold) return make('look_here', 'normal', 'Check the marked area.');
  return make('looks_normal', null, 'Check the piece.', !part.critical && !hidden);
}
