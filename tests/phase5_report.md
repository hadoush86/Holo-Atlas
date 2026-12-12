# Phase 5 report: filters, compare, elevation profile, tests

Generated 2026-12-11. Full machine output: `tests/phase5_results.txt`. Hand spot-check: `tests/phase5_spotcheck.md`.
Screenshots: `tests/screenshots/phase5/`.

## What was built

| Feature | Where | Notes |
|---|---|---|
| Filter sheet | `app/explore.js`, route `#/f`, funnel button in the top bar (badge = active filters) | Grape (accent-insensitive, any name in the encyclopedia), permitted grape skin colour, EU product category, classification, Old/New World, dominant WRB soil, growing degree-days (Winkler Ia–V chips + two sliders), vineyard altitude. Non-matching globe dots shrink to grey and cannot be tapped. |
| Facets | `pipeline/src/build_web.py:facets()` → `data/web/facets.json` | 2,857 regions; grape lists for 1,066; climate, soil and altitude for 1,427 (baked tiles only). A region without baked data is **left out and counted**, never estimated. |
| Compare | route `#/x`, "+ Compare" on every region page, up to 3 regions (kept in localStorage) | GDD + Winkler band, Huglin, growing-season mean, rain, Köppen, altitude (vineyards or whole area, labelled), slope, soil, legal max yield and minimum alcohol, permitted grapes, categories, grapes shared by all. |
| Elevation profile | "Profile" chip on the 3D terrain; tap two points | Line draped on the terrain; SVG chart with climb, descent and steepest gradient; the DEM product and grid are named. |
| Service block | region panel | Serving temperature, glass, decanting, drinking windows, shown where a sourced value exists (Chablis so far). |
| Search | `app/search.js` | Ties (one synonym shared by several VIVC varieties) are now ranked by how many appellations use the grape, so "Ugni Blanc" gives Trebbiano Toscano first. |

## Automated tests (`tests/phase5.mjs`, headless Chromium, SwiftShader WebGL, reduced motion)

**116 checks, 0 failures** across 375×667, 430×932, 932×430 and 760×840 (54–59 s per viewport). Each viewport covers:

- all **111** country pages load
- **50 seeded-random regions** load, the same set at every viewport, 3D tile included where baked (26–27 per viewport); the layer toolbar does not overlap the sheet or the top bar
- elevation profile: two taps draw the chart; the panel does not overlap the sheet or the toolbar
- filters:
  - grape = Nebbiolo narrows 2,857 → 89 and lists Barolo
  - + Winkler II narrows to 17
  - + New World gives 0
  - clearing restores the full count
- after leaving the 3D terrain, the globe is drawn (mean brightness 33–50 vs ~14 for blank) and the filter controls stay inside the sheet
- compare shows 3 regions, and its table scrolls inside its own box
- synonym search: Cannonau → Grenache, Kékfrankos → Blaufränkisch, Primitivo → Zinfandel, Tinta Roriz → Tempranillo, Ugni Blanc → Trebbiano, Spätburgunder → Pinot noir, plus Santorini, Bannockburn and Barolo
- touch targets ≥ 36 px; every control has an accessible name
- WCAG AA text contrast on the globe, the Champagne page and the filter sheet
- no console errors

### Bugs found and fixed in this phase

1. **Crash** on regions whose vineyard statistics have no OSM block (`panel.js` terrainBlock). Two of the random regions failed to open. Fixed.
2. **Blank globe** after leaving a 3D terrain for the filter, compare or grape page: the camera was moved but not re-aimed (`leaveTerrain()` in `main.js`). Found by looking at the screenshots, not by the first version of the suite, so a brightness check was added.
3. **Filter controls overflowed** the sheet; **compare row headers broke letter by letter** in the narrow side panel. Fixed in CSS; overflow check added.
4. **Data:** a Korean black-raspberry wine GI was in the region list (found by the random-region test). It is excluded with a recorded reason. Two misspelled variety names in the EU data were curated, which raised grape links from 25,258 to 25,373 and cut unresolved names from 1,340 to 1,225.

### Pipeline checks (`pipeline/checks/run_checks.py`, full run including boundaries)

**ALL CHECKS PASSED.**

- Schemas: countries, regions, grapes and tile metas.
- Coverage.
- Boundaries: 2,007 checked; 0 outside their country; 0 children outside their parent (after the DGC parcel fix).
- Web tiles: 96 tiles, 1,460 members, 0 problems.

## Brief items not fully met (honest status)

- **60 fps** was not measured. Headless SwiftShader (software WebGL) says nothing about phone GPU frame rate. What is in place:
  - render on demand
  - adaptive pixel ratio (steps down when frames exceed 26 ms)
  - LRU of 3 tiles, with GPU release on eviction
  - WebGL context-loss handling
  - pause when the tab is hidden
  - reduced-motion support

  Real-device profiling still needs a phone.
- **Vintage charts:** not built. The brief allows published sources only. I have not collected a published chart whose licence permits reuse, so nothing is shown rather than an invented one.
- **Food pairings:** not built yet. Pairings must be sourced, and none is in the content files.
- **SAT tasting grid and label decoder:** present for the 8 expert-reviewed regions only (Barolo, Chablis, Champagne, Douro, Mosel, Pauillac, Tokaj, Central Otago).
- **Climate, soil and terrain filters** cover 1,427 of 2,857 regions while baking continues (104 of 483 tiles; jobs running).
- **Argentina** (added after the first report): 119 I.G. + 2 D.O.C. loaded from INV's official list (Sept 2025), with containment parents from INV's location column and INV's own English names (Uco Valley, Tulum Valley...). No boundaries or map points yet, so their pages frame the country. South Africa and Georgia still come only from the UK GI register; their national hierarchies are pending.
- **Chile** (added after Argentina): 119 units from Decreto 464 (Art. 1 and 3 bis, consolidated text of 14 Jul 2026 on LeyChile): 6 wine regions incl. Austral (Decreto 27/2025), subregions, zones, areas, the Rapa Nui area and the Secano Interior special DO. All 61 UK register rows match a decree unit; noted discrepancies: the UK lists Marga-Marga under San Antonio (the decree places it in Aconcagua), plus the UK spellings Puemo and San Clamente. LeyChile refuses plain HTTP clients, so the text was read with a headless browser from the same official host. Suite re-run after Chile: 124/124 passed at all 4 viewports.
- **Chile boundaries**: 116 of the 119 units drawn as the union of the official BCN comuna/province/region polygons named in each legal limit. Flagged approximate: Secano Interior (only the dry-farmed parts of its comunas qualify), Región Austral (open southern limit), and the 3 rural localities Apalta, Los Lingues and Lo Abarca (point only, no outline). Two children sit outside their parent because the decree itself says so (Chillán area, Licantén area); they are documented, not "fixed". The decree's spelling Paiguano is matched to the comuna Paihuano.
- **Georgia** (added after Chile): 33 appellations of origin from the National Wine Agency list (Sakpatenti Nos. 1-5, 787-799, 975-987, 989-990; No. 988 is not on the list), up from the 18 known via the UK register. Georgian names come from the agency's Georgian pages. No boundaries yet.
- **Argentina locations** (IGN, Instituto Geográfico Nacional): 79 outlines and 34 points or department frames for the 121 I.G./D.O.C. The INV list gives each I.G.'s location but not its legal limit, so I.G.s drawn as their namesake province or department are flagged approximate. Valle de Uco and Cuyo use the composition the INV list itself states. Districts (Agrelo, Vistalba, La Consulta…) are points from IGN's BAHRA gazetteer, with no outline. 8 zones the list does not delimit (Patagonia, Valles Calchaquíes, Valles del Famatina, Valle del Tulum, Alto Valle de Río Negro, Quebrada de Humahuaca, Valles Templados, Tafí) have no location.
- **Switzerland**: 63 AOCs from the federal directory (OFAG/BLW, 1 Jan 2026), with cantonal, regional and local levels read from the table's columns. 10 are new to the app, e.g. Aargau, Jura, Dézaley, Calamin, and Rosso/Bianco/Rosato del Ticino. The 32 further Swiss names protected in the UK (Neuchâtel commune designations; traditional names such as Fendant, Dôle, Dorin, Salvagnin, Nostrano) are kept and labelled as not separate AOCs. Locations come from swisstopo swissBOUNDARIES3D 2026-01: cantonal AOCs are drawn as the canton and 4 Neuchâtel designations as their municipality, all flagged approximate (the AOC covers only registered vineyard land); the rest are framed by their canton.
- **South Africa: blocked.** sawis.co.za serves an incomplete TLS certificate chain and this environment's proxy refuses it, so the Wine of Origin hierarchy is not loaded; only the 102 UK-protected WO names are shown. No other source was swapped in.
- Suite re-run after Georgia: 128/128; after Switzerland and the AR/CH locations: 132/132; after Phase 6: 188/188 passed at all 4 viewports.

## Phase 6: guide, grape pictures, motion, appearance, glass

- **Guide**: a five-card tour on first launch, shown once per device and replayable from Settings. A full "How to use" page is at `#/help` and linked from the home sheet. The wording adapts to touch or mouse.
- **Settings** (the ••• button): Appearance (System, Light, Dark), quick tour, full guide, and About with data credits. Sources added: Chile BCN, Argentina IGN/INV, swisstopo/BLW, Georgia NWA, Wikimedia Commons.
- **Grape pictures** (first pass; see the update below): 482 of 1,764 grapes had one.
  - Pictures come from Wikidata (variety items with a VIVC number and an image), checked against Commons for licence: 347 photos and 135 illustrations, mostly Viala & Vermorel *Ampélographie* plates.
  - Every caption names the author and licence and links to the Commons file page.
  - 23 Wikidata images were excluded by hand because they don't show the variety (wine glasses, stamps, castles, vineyard landscapes, other varieties). Reasons are in `pipeline/src/grape_images.py`.
  - The images load from Wikimedia's servers in the visitor's browser. Self-hosting failed: upload.wikimedia.org returned HTTP 429 with a 600 s Retry-After to this build environment after 3 files.
- **Motion**:
  - Globe flights follow a great circle (quaternion slerp), with distance eased in log space and a small altitude hop on long jumps.
  - Duration scales with the angle travelled and the zoom change (0.9–2.8 s), up from a fixed 1.4 s. Measured: Chile → Georgia 2.7 s, peak 1.6° per frame at 60 fps.
  - Globe drag speed scales with altitude (0.035–0.42); damping is 0.065.
  - Terrain: slower orbit (0.42), pinch (0.6) and pan (0.7), zoom towards the finger, a cross-fade from globe to terrain, and a 1.5 s settle into the oblique view.
  - The projection centre is moved to the middle of the visible map (between the floating bar and the sheet).
  - Reduce Motion still jumps without animation.
- **Appearance and materials**:
  - Light and dark palettes; the theme is applied before first paint, and the 3D background and browser theme colour follow it.
  - Translucent "glass" panels: background blur and saturation, specular top edge, hairline rim and soft shadow.
  - Floating capsule controls over a full-bleed map, iOS-style segmented controls, 44 px targets and the system font.
  - Fallbacks: solid panels with Reduce Transparency, stronger edges with Increase Contrast.
  - This is a web approximation of Apple's Liquid Glass. Real refraction and lensing are not available to web pages.
- **Tests added**: tour (shown, 5 steps, remembered, not reshown), full guide, grape picture with licence and credit (Wikimedia served from a local stand-in), switching appearance through Settings, and WCAG AA contrast in both light and dark on 5 routes.

## After Phase 6: grape pictures, Georgia specifications, Moldova register

- **Grape pictures, second pass: 531 of 1,782 grapes** have a freely licensed picture (396 photos, 135 illustrations). Sources, in order of preference:
  1. JKI grapevine collection reference photos (VIVC, on Commons): 59. A cluster photographed in the field is preferred over a lab shot or a whole plant.
  2. Wikidata variety image: 430.
  3. Wikipedia article image, hand-checked: 30.
  4. Viala & Vermorel *Ampélographie* plates (1901–1910), matched to the variety by hand: 12.
- **Every other grape** shows a generic cluster drawing, made for the app (CC0) and tinted to the VIVC berry colour. Its caption says plainly that it is not that variety.
  - Commons full-text search is effectively closed to this environment ("too busy" and rate limits), so only batch APIs were used. Varieties pictured on Commons but not linked from Wikidata may still be missed.
  - The 18 Georgian and Moldovan varieties added in this pass have no picture yet.
- **Georgia, specifications**: all 33 product specifications parsed (30 in English, plus 4 in Georgian for pages without an English file). Results:
  - Permitted grapes, linked to VIVC.
  - Vineyard altitude, where the specification sets one.
  - A location for every appellation: 19 approximate outlines (hull of the listed villages, widened by 1.5 km) and 14 points.
  - Not linked to a grape:
    - Mujuretuli: VIVC treats it as a synonym of Aleksandrouli, while Georgian law names two varieties.
    - Kabistoni and Dzelshavi: ambiguous names.
    - Chitistvala and Kakhuri Mtsvivani: no VIVC match.
  - **Kvareli and Kindzmarauli** state 41.50°N in their specifications, 50–58 km from the villages they list. That is probably a typo; their points use the villages instead.
- **Moldova, national register** (AGEPI database of appellations of origin and geographical indications, read with a headless browser):
  - Seven wine names are protected. Their single documents are saved in `pipeline/raw/md_agepi/`.
    - DOP: Romăneşti DO-1, Ciumai DO-7, Dealul Craveţ DO-14, **Tigheci DO-16** (registered 13 Apr 2026; new to the app, under Valul lui Traian).
    - IGP: Codru IG-1, Valul lui Traian IG-3, Ştefan Vodă IG-4.
  - Excluded:
    - Divin IG-2 (brandy) and Nistreni DO-15 (fruit spirit): not wine.
    - Taraclia, Aligote de Taraclia and Chardonnay de Taraclia (refused) and Mereni (withdrawn): never protected.
  - Permitted grapes come from each single document; 12 Moldovan and ex-Soviet crossings were added to the grape list from VIVC. "Traminer roz/rosé" is left unlinked because VIVC gives it as a synonym of both Gewürztraminer and Savagnin Rose. Ciumai has no single document in the register, so it has no grape list.
  - All locations are approximate:
    - Valul lui Traian and Ştefan Vodă: the districts the register names (Natural Earth). For Valul lui Traian these total about 5,700 km², matching the register's 570,000 ha. Ştefan Vodă's registered area is only 10,000 ha, so its outline is the containing districts.
    - Codru: hull of its 15 named wine centres.
    - Tigheci: hull of 90 of its 91 listed localities (Bulgărica is not in GeoNames).
    - Ciumai: hull of its 4 villages.
    - Romăneşti and Dealul Craveţ: points (2 villages each).
- **Brazil, INPI register**: all 173 of INPI's technical sheets for registered geographical indications were downloaded and filtered by product, so none is missed by name.
  - **13 are wine** (10 IP, 3 DO), up from the single EU-protected Vale dos Vinhedos.
    - IP: Vale dos Vinhedos (2002), Pinto Bandeira, Altos Montes, Monte Belo, Farroupilha, Campanha Gaúcha, Vinhos de Altitude de Santa Catarina, Vale do São Francisco, Bituruna, Vinhos de Inverno Sul de Minas.
    - DO: Vale dos Vinhedos (2012), Vales da Uva Goethe, Altos de Pinto Bandeira.
  - Outlines come from IBGE's official municipal and district limits.
    - Santa Catarina, Vale do São Francisco and Bituruna are exact: their legal limits *are* municipal limits. Their areas match the stated ones within 1%.
    - Campanha Gaúcha is drawn from the municipalities and districts it names (43,326 km² against 44,365 km² stated). Two districts it includes only in part are left out.
    - The rest are approximate.
      - Their legal limits follow watersheds, altitude or a field survey.
      - Where the sheet gives extreme coordinates, the named municipalities are clipped to that box.
      - These outlines are 2–3 times larger than the legal area, and each note gives both areas.
  - Permitted varieties are set in each IG's *Caderno de Especificações Técnicas* (linked on its page) and are not parsed yet.
- **South Africa, Wine of Origin scheme**:
  - The official SAWIS site (sawis.co.za) is still blocked: it serves an incomplete TLS certificate chain, and the network proxy refuses it. Also unreachable: nda.gov.za, dalrrd.gov.za, daff.gov.za, wsb.org.za and wineandspiritboard.co.za. gov.za is reachable, but its search needs JavaScript.
  - Source used instead: *Production areas defined in terms of the Wine of Origin Scheme* (February 2026), the official list of WO units, as published by Wines of South Africa (WOSA), the industry's trade body. It is labelled **secondary** for that reason.
  - Loaded: the full hierarchy of 149 units (Greater Cape; 7 geographical units; Cape Coast; 6 regions; 32 districts; 102 wards). That matches WOSA's own count of 32 districts and some 102 wards. 98 units match WO names already in the UK register; 51 are new.
  - Four UK-protected names are not in the February 2026 list: Boberg, Cape Point, Stilbaai East and Tygerberg. They are kept, with a note saying so.
  - No official WO boundaries were reachable, so all locations are approximate:
    - The 7 geographical units use province outlines (Natural Earth).
    - 63 of 140 regions, districts and wards have a point at the place they are named after (GeoNames, CC BY 4.0). A point is used only if it is in the right province and near its parent's point.
    - The remaining 77 units have no location yet.
  - The estate-units list (May 2026) was downloaded but is not used.
- **Not reached**:
  - Moldova's ONVV site (onvv.md) is unreachable from this environment (proxy: connect unreachable). Nothing was taken from it.
  - Uruguay: not started. INAVI's regional zoning is not a GI register, and there is no INPI-style list to read.
- Suite after Georgia, Moldova, Brazil and the grape pictures: 188/188 passed at all 4 viewports. It was re-run on one viewport with Tigheci, Romăneşti, Vale dos Vinhedos and Campanha Gaúcha added to the fixed sample: all passed.
- **Countries without wine removed from the app**: the 11 countries where OIV records vineyards but no wine production (Afghanistan, Bahrain, Grenada, Honduras, Kuwait, Libya, Pakistan, Qatar, Saudi Arabia, United Arab Emirates, Yemen) and Iran (historical wine culture only; commercial wine is prohibited) no longer appear on the globe, in the country list or in search. Their records stay in `data/countries.json` to show they were checked. 99 countries remain. The 26 countries the brief names as wine-producing but OIV does not record (for example Ireland, Sweden, Norway, Kenya, Vietnam) are kept, marked "wine (unverified)".
- **Country names on the globe**: names sit at Natural Earth's label points. Larger countries show first, and more appear as you zoom in. Names on the far side of the globe, or overlapping a larger country's name, are hidden. The selected country's name is shown in gold.

## Feel, favourites and more verified data

- **Globe motion**: one-finger drag now keeps the touched spot under the finger at any zoom, as in map apps, instead of turning at a fixed rate. A flick glides on with a time-based slowdown (about a quarter of a second). The terrain view's controls are stepped at a fixed 60 Hz, so a flick travels the same distance on a 30, 60 or 120 Hz screen. Uneven refresh rates were the likely cause of the motion feeling different on a phone.
- **Markers**: the flat dots are now small glowing markers with a thin dark edge (gold = 3D terrain, pink = protected appellation, blue = other). From afar only top-level regions show; sub-regions and premiers crus appear as you zoom in. The sun follows the viewer, there is a faint starfield in dark mode, and the app opens with a sweep in from the Atlantic. Page content eases in.
- **Favourites**: a star on every country, region and grape page; a star button in the top bar lists them, and the home page shows the latest five. They are stored on the device only.
- **EU PGIs** (382 with a single document on file): main grape varieties from section 6 of each eAmbrosia single document (339 regions). Names are matched only to the verified EU name list or an exact VIVC prime name; 2,373 names stay unmatched, mostly varieties not in the atlas grape list or ambiguous names. Locations: 377 PGIs are drawn as the NUTS areas their single document names (GISCO NUTS, matched by code and name across the 2006–2021 versions). All are marked approximate, because the demarcated area can be smaller. Three codes did not match a NUTS version (Dealurile Olteniei RO415, Dealurile Munteniei RO313, Tejo PT185), and Bergamasca lists no NUTS area.
- **French premiers crus and other DGCs** (915): they take the permitted varieties of their parent appellation, whose specification governs them. A note says so, and that the specification can restrict a named unit further.
- **Brazil**: authorised varieties for all 13 wine GIs, from Art. 2 or Art. 6 of each INPI Caderno. Five were text PDFs; eight were scans, read by OCR and checked by eye. 181 names were mapped by hand to VIVC grapes; 17 are left unmatched with a reason, for example Brazilian Moscato Branco, Peverella, Goethe Primo, and the generic "Malvasias".

## Official texts, every listed country confirmed, the Middle East

- **Israel excluded** by project rule at the owner's request, like the USA, Spain and Australia: not drawn, listed or searched. No grape in the atlas has Israel as its origin.
- **Countries named in the brief without OIV wine data**: all 26 were checked on the web on 2026-12-12. Every one has named producers making grape wine today, for example Lusca (Ireland), Arilds Vingård (Sweden), Hatten Wines (Bali), Stone Castle (Kosovo) and Bodegas Pomar (Venezuela). So none was removed. Each is now plain "wine", with a note naming the producers and two secondary sources (news, tourism or trade pages). OIV still records no production for them.
- **Middle East**:
  - No Middle East country outside Turkey has a wine appellation law that could be reached.
  - Lebanon (Bekaa Valley, Batroun, Mount Lebanon, Jezzine), Jordan (Mafraq, Madaba, Jerash), Palestine (Cremisan near Bethlehem, Taybeh), Syria (Domaine de Bargylus, Jebel al-Ansariyeh), Egypt (Alexandria hinterland, Beni Hasan, Luxor) and Iraq (Shaqlawa) now have wine-growing areas. They come from secondary sources (encyclopedia, news), carry the status "unregulated", and are shown as approximate GeoNames points with Arabic and English names.
  - **Turkey**: the TÜRKPATENT GI register (reachable) holds one Turkish wine GI, *Avşa Adakarası Şarabı* (mahreç işareti No 1735, 2025, Avşa island). It is added with its official description, translated from Turkish by the assistant (the offline translation was unusable) and labelled as such. The register's many "… Üzümü" grape GIs are table or drying grapes and are left out.
- **The wine and the place (official texts)**:
  - For EU appellations with a single document on file, section 2 (description of the wine) and the "link with the geographical area" section (history, land, people) are shown.
  - They are machine-translated offline with Argos Translate. They are labelled as machine translations, with the original text one tap away. English translations from EUR-Lex were not reachable: it answers automated requests with a bot challenge.
  - Croatian has no offline model, so Croatian texts are shown in Croatian.
  - The old "Phase 4 / lead wine authority" placeholders are gone. Where no official text exists, the panel says so in one line.
  - **Food pairings** and sommelier notes have no official or openly licensed source, so they are not shown rather than written by hand.
