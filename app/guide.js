// First-run tour (five short cards) and the full "How to use" guide (#/help).
// The tour shows once per device (localStorage 'ta-onboarded'); it can be replayed from Settings.
import { esc } from './util.js';

const fine = () => matchMedia('(pointer: fine)').matches; // mouse/trackpad vs touch wording

function steps() {
  const t = !fine();
  return [
    { ill: '🍇', title: 'Welcome to Terroir Atlas',
      body: `<p>The world's wine regions on <b>real terrain</b>: satellite imagery draped over measured elevation, with sourced facts on
        grapes, soils, climate and wine law.</p><p>Here is a 30-second tour. You can replay it any time from Settings.</p>` },
    { ill: '🌍', title: 'Explore the globe',
      body: `<div class="gest">
        <b aria-hidden="true">${t ? '☝️' : '🖱️'}</b><span>${t ? 'Drag with one finger' : 'Drag'} to turn the globe.</span>
        <b aria-hidden="true">${t ? '🤏' : '🔍'}</b><span>Pinch or scroll to zoom. Turning slows down as you get closer, so you can aim.</span>
        <b aria-hidden="true">👆</b><span>${t ? 'Tap' : 'Click'} a country or a dot to fly there.</span></div>
        <p>Dots: <b style="color:var(--accent)">gold</b> regions have 3D terrain; <b style="color:var(--wine)">pink</b> are protected appellations
        (EU PDO, New Zealand GI); <b style="color:var(--link)">blue</b> are other official regions. Sub-regions appear as you zoom in. Tap the ☆ on any page to keep it in your favourites.</p>` },
    { ill: '⛰️', title: 'Walk the terrain',
      body: `<div class="gest">
        <b aria-hidden="true">${t ? '☝️' : '🖱️'}</b><span>${t ? 'One finger' : 'Left-drag'} orbits around the vineyards.</span>
        <b aria-hidden="true">${t ? '✌️' : '⇧'}</b><span>${t ? 'Two fingers move the map; pinch zooms towards your fingers' : 'Right-drag or Shift-drag moves the map; scroll zooms to the pointer'}.</span></div>
        <p>The chips on top switch layers: <b>Soil</b>, <b>Vineyards</b>, <b>Slope</b> and <b>Aspect</b>. <b>Profile</b> draws an elevation
        cross-section between two points you ${t ? 'tap' : 'click'}.</p>` },
    { ill: '🔎', title: 'Find, filter, compare',
      body: `<p><b>Search</b> knows regions, villages, grapes and their synonyms (try "Spätburgunder" or "Khashmi").</p>
        <p>The <b>filter</b> button narrows regions by grape, soil, warmth (growing degree days), altitude and classification.
        Save regions with <b>Compare</b> to see them side by side.</p>` },
    { ill: '✨', title: 'Make it yours',
      body: `<p><b>Beginner</b> keeps the panel simple; <b>Expert</b> adds legal detail, rule texts and raw values.</p>
        <p>Open <b>Settings</b> (top right) for Light, Dark or System appearance, this tour and the full guide.</p>
        <p>The <b>‹</b> button and the breadcrumbs take you back up a level. ${t ? 'Drag the sheet handle to see more.' : ''}</p>` },
  ];
}

let dlg, i = 0;
function render() {
  const s = steps(), st = s[i];
  dlg.innerHTML = `<div class="ill" aria-hidden="true">${st.ill}</div><h1 id="tour-title">${esc(st.title)}</h1>${st.body}
    <div class="dots" aria-hidden="true">${s.map((_, k) => `<i class="${k === i ? 'on' : ''}"></i>`).join('')}</div>
    <p class="sr-only" aria-live="polite">Step ${i + 1} of ${s.length}</p>
    <div class="nav"><button class="btn" data-t="skip">${i === s.length - 1 ? 'Close' : 'Skip'}</button>
    <span>${i > 0 ? '<button class="btn" data-t="prev">Back</button> ' : ''}<button class="btn primary" data-t="next">${i === s.length - 1 ? 'Start exploring' : 'Next'}</button></span></div>`;
  dlg.querySelector('[data-t="next"]').focus();
}
function done() { try { localStorage.setItem('ta-onboarded', '1'); } catch {} dlg.close(); }

export function startTour() {
  dlg = document.getElementById('tour');
  i = 0; render();
  if (!dlg.open) dlg.showModal();
  dlg.querySelector('[data-t="next"]').focus();
}
export function maybeTour() {
  let seen = false; try { seen = !!localStorage.getItem('ta-onboarded'); } catch {}
  if (!seen) startTour();
}
document.addEventListener('click', e => {
  const b = e.target.closest('#tour [data-t]'); if (!b) return;
  const n = steps().length, a = b.dataset.t;
  if (a === 'skip' || (a === 'next' && i === n - 1)) return done();
  i = Math.max(0, Math.min(n - 1, i + (a === 'next' ? 1 : -1))); render();
});
document.addEventListener('keydown', e => {
  if (!dlg?.open) return;
  if (e.key === 'ArrowRight') dlg.querySelector('[data-t="next"]').click();
  if (e.key === 'ArrowLeft') dlg.querySelector('[data-t="prev"]')?.click();
});
document.addEventListener('close', e => { if (e.target.id === 'tour') { try { localStorage.setItem('ta-onboarded', '1'); } catch {} } }, true);

/** Full guide, shown in the sheet at #/help. */
export function guideHTML() {
  const t = !fine();
  const tap = t ? 'Tap' : 'Click';
  return `<h1>How to use Terroir Atlas</h1>
  <p class="sub">Three levels: the world globe, a country, and a region in 3D. Everything you see links to its source.</p>
  <p><button class="rowbtn" data-guide="tour">▶︎ Replay the quick tour</button></p>

  <h2>Moving around</h2>
  <dl>
    <dt>Globe</dt><dd>${t ? 'Drag with one finger to turn; pinch to zoom' : 'Drag to turn; scroll or pinch the trackpad to zoom'}.
      Drag sensitivity follows your altitude, so close to the ground small movements stay small.</dd>
    <dt>Terrain</dt><dd>${t ? 'One finger orbits; two fingers move the map; pinch zooms towards your fingers'
      : 'Left-drag orbits; right-drag or Shift-drag moves the map; scroll zooms towards the pointer'}. The view cannot go below the horizon.</dd>
    <dt>Flights</dt><dd>${tap}ping a place flies there along the shortest arc, rising a little on long jumps and taking longer the further it goes.
      With the system setting "Reduce Motion" the app jumps without animating.</dd>
    <dt>Keyboard</dt><dd>Tab reaches every control; the map pins are listed for screen readers. Esc closes dialogs; arrow keys step through the tour.</dd>
  </dl>

  <h2>Getting back</h2>
  <p>Use <b>‹</b> (top left) to go up one level, or the breadcrumbs on wide screens. The browser's back button works too: every view has its own
  address, so you can bookmark or share a region.</p>

  <h2>Reading the globe</h2>
  <ul class="list">
    <li><b style="color:var(--accent)">Gold dots</b>: regions with 3D terrain ready to open.</li>
    <li><b style="color:var(--wine)">Pink dots</b>: protected appellations (EU PDO, New Zealand GI) without terrain yet.</li>
    <li><b style="color:var(--link)">Blue dots</b>: other official regions and geographical indications.</li>
    <li>From afar only the main regions show; their sub-regions and villages appear as you zoom in.</li>
    <li>Drag the globe: the spot under your finger follows it. Flick to let it glide.</li>
    <li><b>☆ Favourites</b>: tap the star on a country, region or grape page; the star button at the top lists them. They stay on this device.</li>
    <li>Gold outlines: wine-producing countries. Grey: historical or vine-growing only. The United States, Spain, Australia and Israel are not covered by project rule.</li>
  </ul>

  <h2>The 3D terrain</h2>
  <ul class="list">
    <li><b>Vineyards</b>: mapped vineyard parcels (OpenStreetMap) highlighted on the imagery.</li>
    <li><b>Soil</b>: the most probable soil group (World Reference Base) from ISRIC SoilGrids: a 250 m model, not a field survey, so it cannot show terraces or the parent rock of a cru.</li>
    <li><b>Slope</b> and <b>Aspect</b>: steepness and the compass direction slopes face, from the elevation model.</li>
    <li><b>Profile</b>: ${tap.toLowerCase()} two points to draw the elevation cross-section between them.</li>
    <li>The badge "Vertical ×" shows how much the relief is exaggerated so that gentle slopes stay readable.</li>
    <li>White outlines are sub-zones of the region you opened; grey outlines are neighbouring appellations on the same terrain tile.</li>
  </ul>

  <h2>The panel</h2>
  <p>On a phone the panel is a sheet at the bottom: drag or ${tap.toLowerCase()} its handle to expand it. On tablets, unfolded foldables and in landscape it sits beside the map.
  <b>Beginner</b> shows the essentials; <b>Expert</b> adds legal levels, rule texts and raw numbers.</p>

  <h2>Search, filter and compare</h2>
  <ul class="list">
    <li>Search finds countries, regions, villages and grapes, with or without accents and by synonym.</li>
    <li>The filter button narrows regions by grape, grape colour, wine category, soil, warmth (growing degree days), altitude, classification and Old or New World.</li>
    <li>Add regions to <b>Compare</b> from their page, then open the comparison table from the filter sheet.</li>
  </ul>

  <h2>Grapes</h2>
  <p>Every grape page shows its origin, colour, parentage and synonyms from VIVC and the regions that permit it. The picture is, in order of preference:
  a reference photo from the JKI grapevine collection (the institute behind VIVC), a free photo from Wikimedia Commons, or a hand-coloured plate of
  the variety itself: Viala &amp; Vermorel's <i>Ampélographie</i> (1901–1910), the Kreuzers' ampelographic drawings or the USDA pomological watercolours. The caption names the author and licence. Every picture was checked by eye. Where no free picture
  of the variety itself exists yet, a drawing of a standard bunch in the variety's berry colour (from VIVC) is shown and captioned
  as an illustration, not a photo.</p>

  <h2>Appearance and offline use</h2>
  <p>Settings offers Light, Dark or System (follows your device). Install the app from your browser's share or menu (on iPhone: Share, then Add to Home Screen);
  pages and terrain you have opened stay available offline.</p>

  <h2>About the data</h2>
  <p class="note">Facts carry a source link. Values that are unknown are shown as unknown rather than estimated, and boundaries that are approximate say so.
  Climate values describe grid cells of 1–4 km, not individual slopes.</p>`;
}
