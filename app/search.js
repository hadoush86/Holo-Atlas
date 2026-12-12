// Fuzzy, accent-insensitive search over countries, regions (local/translit/alt names) and grapes (incl. synonyms).
import { getJSON, norm } from './util.js';

let items = null;
const tri = s => { const t = new Set(), p = `  ${s} `; for (let i = 0; i < p.length - 2; i++) t.add(p.slice(i, i + 3)); return t; };

export async function load() {
  if (items) return items;
  const raw = await getJSON('data/web/search.json');
  // trigrams computed once here, not on every keystroke (audit item 9)
  items = raw.map(x => ({ ...x, tris: x.n.map(k => tri(k)) }));
  return items;
}

/** Score: exact name 100 > prefix 80 > word-prefix 70 > substring 55 > trigram similarity (>= .45) 30-50. Kind tie-break. */
export function query(q, limit = 12) {
  const nq = norm(q);
  if (!items || nq.length < 2) return [];
  const qt = tri(nq);
  const out = [];
  for (const it of items) {
    let best = 0, via = null;
    for (let j = 0; j < it.n.length; j++) {
      const k = it.n[j];
      let s = 0;
      if (k === nq) s = 100;
      else if (k.startsWith(nq)) s = 80 - Math.min(10, (k.length - nq.length) / 4);
      else if (k.includes(' ' + nq)) s = 70;
      else if (k.includes(nq)) s = 55;
      else if (nq.length >= 4 && Math.abs(k.length - nq.length) <= 6) {
        const kt = it.tris[j]; let inter = 0; for (const t of qt) if (kt.has(t)) inter++;
        const dice = 2 * inter / (qt.size + kt.size);
        if (dice >= 0.45) s = 30 + 20 * dice;
      }
      if (s > best) { best = s; via = k; }
    }
    if (best) {
      const kindBoost = it.k === 'country' ? 3 : it.k === 'region' ? 2 : 1;
      const viaSynonym = norm(it.t) !== via;
      // a grape found only through one of its synonyms ranks below regions and countries with the same match
      const synPenalty = it.k === 'grape' && viaSynonym ? 8 : 0;
      out.push({ ...it, tris: undefined, score: best + kindBoost - synPenalty, via: viaSynonym ? via : null });
    }
  }
  // ties (e.g. a synonym shared by several VIVC varieties): the grape used in more appellations first
  out.sort((a, b) => b.score - a.score || (b.w || 0) - (a.w || 0) || a.t.localeCompare(b.t));
  return out.slice(0, limit);
}
