// Appearance: System (follows the device), Light or Dark. The choice is stored on the device only.
// index.html applies the stored theme before first paint (no flash); this module keeps it in sync afterwards.
const KEY = 'ta-theme';
const mq = matchMedia('(prefers-color-scheme: dark)');
const listeners = new Set();

export function themePref() {
  try { return localStorage.getItem(KEY) || 'system'; } catch { return 'system'; }
}
export function resolvedTheme(pref = themePref()) {
  return pref === 'system' ? (mq.matches ? 'dark' : 'light') : pref;
}
export const isDark = () => document.documentElement.dataset.theme !== 'light';

function apply() {
  const t = resolvedTheme();
  document.documentElement.dataset.theme = t;
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = t === 'dark' ? '#0b0f14' : '#e9eef4';
  listeners.forEach(f => f(t));
}
export function setTheme(pref) {
  try { localStorage.setItem(KEY, pref); } catch {}
  apply();
}
export function onTheme(f) { listeners.add(f); }
mq.addEventListener?.('change', () => { if (themePref() === 'system') apply(); });
apply();

/** Scene colours per appearance (the 3D background behind the globe and the terrain). */
export const sceneBg = () => (isDark() ? 0x0b0f14 : 0xd9e2ec);
