// Favourites: countries, regions and grapes the user stars. Kept on this device only (localStorage), never sent anywhere.
import { esc } from './util.js';

const KEY = 'ta-favs';
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
const write = l => { try { localStorage.setItem(KEY, JSON.stringify(l)); } catch {} };
const listeners = new Set();

export const list = () => read();
export const has = (k, id) => read().some(f => f.k === k && f.id === id);
export function toggle(k, id, name) {
  const l = read(), i = l.findIndex(f => f.k === k && f.id === id);
  if (i >= 0) l.splice(i, 1); else l.unshift({ k, id, name, t: Date.now() });
  write(l); listeners.forEach(fn => fn(l));
  return i < 0;
}
export const onChange = fn => listeners.add(fn);

const HREF = { c: 'c', r: 'r', g: 'g' }, KIND = { c: 'Country', r: 'Region', g: 'Grape' };
const STAR = on => `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z"
  fill="${on ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`;

/** Star button for a sheet header. */
export function starButton(k, id, name) {
  const on = has(k, id);
  return `<button class="fav-star${on ? ' on' : ''}" data-fav="${k}" data-fav-id="${esc(id)}" data-fav-name="${esc(name || id)}"
    aria-pressed="${on}" aria-label="${on ? 'Remove from' : 'Add to'} favourites">${STAR(on)}</button>`;
}
export function paintStar(btn) {
  const on = has(btn.dataset.fav, btn.dataset.favId);
  btn.classList.toggle('on', on); btn.setAttribute('aria-pressed', String(on));
  btn.setAttribute('aria-label', `${on ? 'Remove from' : 'Add to'} favourites`); btn.innerHTML = STAR(on);
}

export function rows(l = read()) {
  return l.map(f => `<div class="fav-row"><button class="rowbtn" data-go="#/${HREF[f.k]}/${encodeURIComponent(f.id)}">${esc(f.name)}
      <span class="src">${KIND[f.k]}</span></button>${starButton(f.k, f.id, f.name)}</div>`).join('');
}

export function favSheet() {
  const l = read();
  return `<h1>Favourites</h1><p class="sub">Saved on this device only.</p>
    ${l.length ? rows(l) : `<p class="empty-fav">${STAR(false)}<br>Tap the star on any country, region or grape to keep it here.</p>`}`;
}
