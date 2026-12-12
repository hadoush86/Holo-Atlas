// Wine-label entry effect (Part 1B): while the camera flies in, a soft cloud layer parts, the region name writes
// itself in gold ink with the country on a small line beneath, the appellation stamp and year press in like a seal
// (app data only, omitted where missing) and the label lifts away as the 3D terrain appears.
// Full effect about 2.6 s, about 1 s for a region opened before; any tap or key skips; off under reduced motion.
import { esc } from './util.js';

const SEEN_KEY = 'ta-seen';
function seenBefore(id) {
  try { return (JSON.parse(localStorage.getItem(SEEN_KEY) || '[]')).includes(id); } catch { return false; }
}
function markSeen(id) {
  try {
    const a = JSON.parse(localStorage.getItem(SEEN_KEY) || '[]').filter(x => x !== id);
    a.push(id); localStorage.setItem(SEEN_KEY, JSON.stringify(a.slice(-500)));
  } catch {}
}

/** Short stamp code from the official level label, or the EU type; null when nothing short and true is known. */
export function stampCode(lvl, euType) {
  const l = (lvl || '').trim();
  if (/^(PDO|PGI|DOCG|DOC|IGT|DOCa|DAC|AOC\/AOP|AOC|AOP|IGP|DOP|DO|IP|DGC)$/.test(l)) return l;
  const m = l.match(/^(D\.O\.C\.|DOP|DO|IGP|IP|AOC|WO)\b/); if (m) return m[1];
  const p = l.match(/\(([A-Z]{2,5})\)\s*$/); if (p) return p[1];
  if (/^Registered GI$|^Enduring GI/.test(l)) return 'GI';
  if (/^Appellation of origin/.test(l)) return 'AO';
  return euType || null;
}
/** "since 1936" from the national creation year, else "EU since 1973" from the EU protection date. */
export function stampYear(cl) {
  const y = cl?.year_created?.value;
  if (y) return `since ${y}`;
  const e = (cl?.eu_protection_date || '').slice(0, 4);
  return /^\d{4}$/.test(e) ? `EU since ${e}` : null;
}

let current = null;
/** Remove any running effect at once (navigation away, or a skip). */
export function cancelEntry() { if (current) current.remove(); }

/**
 * Start the effect over the map. Returns null under reduced motion. Otherwise:
 *  T      full duration in ms,
 *  skipped  a promise that resolves when the user taps or presses a key,
 *  lift()   lifts the label away (call once the terrain is in place), resolves when gone.
 */
export function startEntry(host, { id, name, country, code, year, reduced }) {
  cancelEntry();
  if (reduced) return null;
  const T = seenBefore(id) ? 1000 : 2600;
  markSeen(id);
  const el = document.createElement('div');
  el.id = 'entry'; el.setAttribute('role', 'presentation');
  el.style.setProperty('--T', `${T}ms`);
  const fs = Math.max(26, Math.min(64, Math.round(1150 / Math.max(8, name.length))));
  el.innerHTML = `
    <div class="cloud l"></div><div class="cloud r"></div>
    <div class="label">
      <svg viewBox="0 0 720 110" aria-hidden="true"><text x="360" y="78" text-anchor="middle" style="font-size:${fs}px"${name.length * fs * 0.5 > 700 ? ' textLength="700" lengthAdjust="spacingAndGlyphs"' : ''}>${esc(name)}</text></svg>
      <div class="country">${esc(country)}</div>
      ${code || year ? `<div class="seal">${code ? `<b>${esc(code)}</b>` : ''}${year ? `<span>${esc(year)}</span>` : ''}</div>` : ''}
    </div>
    <span class="sr-only">Opening ${esc(name)}</span>`;
  host.appendChild(el);
  let skipRes, gone = false;
  const skipped = new Promise(r => { skipRes = r; });
  const remove = () => {
    if (gone) return; gone = true; el.remove();
    window.removeEventListener('keydown', onKey, true);
    if (current === api) current = null;
  };
  const skip = e => { e?.preventDefault?.(); e?.stopPropagation?.(); remove(); skipRes(); };
  const onKey = e => { if (e.key !== 'Tab') skip(e); };
  el.addEventListener('pointerdown', skip);
  window.addEventListener('keydown', onKey, true);
  const t0 = performance.now();
  const api = {
    T, skipped, remove,
    /** Resolves when the label has been written and stamped (at once if skipped). */
    ready() { return gone ? Promise.resolve() : Promise.race([skipped, new Promise(res => setTimeout(res, Math.max(0, T * 0.82 - (performance.now() - t0))))]); },
    lift() {
      if (gone) return Promise.resolve();
      // never lift before the label has been written and stamped
      const wait = Math.max(0, T * 0.82 - (performance.now() - t0));
      return new Promise(res => setTimeout(() => {
        if (gone) return res();
        el.classList.add('lift');
        setTimeout(() => { remove(); res(); }, T * 0.18 + 40);
      }, wait));
    },
  };
  current = api;
  return api;
}
