# Terroir Atlas: progress on the 12 December 2026 requests

Kept current as work lands on `feature/phase5-app`. The full request list is `requests-2026-12-12.md` in the project
folder (summarised here by its own numbering). Live version: `ta-v8-7` (deployed 12 Dec, about 14:05 UTC), at
https://hadoush86.github.io/Terroir-Atlas/ (the repository was renamed from Holo-Atlas on 12 Dec; the old address no
longer works). Extra terrain tiles are served from the second site https://hadoush86.github.io/Terroir-Atlas-Tiles/
(repository hadoush86/Terroir-Atlas-Tiles). The newest section is first; older sections below are the record of the earlier
sessions and are kept as they were written, so where they disagree, the newer section wins.

## Second cloud session, part 5 (12 Dec, from about 17:40 UTC): grape pictures checked by eye

Hadoush asked (17:36 UTC): confirm every grape photo was gone through, delete any generic illustrations, and where no
real photo exists, a hand illustration close to the real grape's colour and shape is fine.

- **Every picture looked at.** All 534 picked pictures were looked at in Commons gallery previews (Special:ExpandTemplates
  with a `<gallery>`, which loads the thumbnails from Wikimedia). Log: `pipeline/raw/commons/grape_review_12dec.txt`
  (numbers index `grape_review_12dec_order.json`). Every picture shipped after the removals (replacements and new
  drawings) was looked at too.
- **Removed 52 pictures** (`pipeline/raw/commons/grape_images_rejected.json`, read by `grape_images.py`; a rejected file
  is passed over and the next candidate is tried): 45 were not the grapes (wine bottles and glasses, leaves only, vineyard
  signs and landscapes, a stamp, a map of Italy, a drying room); 2 used a name VIVC also gives another variety (the
  "Albillo" photo stays on Albillo Real, the "Muscat noir" plate on Muscat à petits grains noirs); 1 search hit was a
  different variety (Malvasia bianca di Candia on Malvasia bianca); 4 drawing matches were dropped (two too-common names,
  "Labrusca" and "King"; a white plate on pink Chasselas rose). The name search's rules now also drop "Malvasia" and
  titles about nebulae or the harvest.
- **Generic drawings deleted.** The five colour-only cluster drawings (`app/img/cluster-*.svg`) are gone. A grape with no
  picture of its own says "No freely licensed picture of X has been found yet." (guide and credits updated).
- **Hand drawings of the variety itself** (`pipeline/src/grape_drawings.py`): lists Commons' ampelography collections
  (Kreuzer, Felloni, Viala & Vermorel, USDA Pomological Watercolor collection, botanical illustrations; 861 files) and
  keeps a drawing only when its title, or for the USDA watercolours its description ("Image of the X variety of
  grapes"), names exactly one grape (name or a VIVC synonym no other grape has). 13 grapes gained one; each was checked
  against VIVC's berry colour. Commons' collections mostly hold well-known varieties that already had a picture.
- **No generated drawings.** Shape descriptors (OIV bunch and berry shape) are not available for these varieties here
  (VIVC passports give berry colour only), so a generated picture would be colour-only, the same as the generic one.
- **Counts (all 1,782 grapes, ta-v8-9):** 366 real photos; 142 illustrations of the named variety (hand-coloured plates,
  drawings, 1 painting); 1,274 without a picture (the page says so). Kinds fixed: Agawam (painting), Aligoté and
  Roussanne (Felloni drawings) count as illustrations.
- **Terrain fix:** the bake stopped on Copernicus squares that are not published because they are all ocean (Attica,
  Dodecanese, Zuid-Holland, Jylland, Dobrogea). `bake_tiles.py` now checks Copernicus' own tile lists (GLO-30 and
  GLO-90 `tileList.txt`, fetched when missing): a square absent from both lists is sea; any other absent square still
  stops the bake. Those tiles now build.
- **Colour drawings (Hadoush's decision, 18:17 UTC, ta-v8-10):** offered drawings in each grape's true berry colour with a
  standard bunch shape for the grapes without a picture, and he chose them ("Add colour drawings"). 1,224 grapes now
  show one of five drawings (`app/img/cluster-{blanc,noir,rouge,rose,gris}.svg`, made for this app, CC0) captioned
  "Illustration, not a photo: berry colour of X from VIVC …; standard bunch shape". VIVC gives no bunch or berry shape,
  so the shape is the same for all. The 50 grapes with no recorded colour keep the plain "no picture" line. Real photos
  (366) and drawings of the variety itself (142) still come first. Checked live on Abbuoto, Chardonnay Rose and Amos.
- **The 50 grapes with no colour (Hadoush, 18:23 UTC: "For these 50 grapes get the illustrated version once you update
  all the data and the specs"; ta-v8-11, about 19:30 UTC):** searched again for a berry colour before giving any a
  drawing. VIVC passport-data search of all 50 variety numbers, read in a browser on 12 Dec: the berry-colour column is
  empty for every one. Wikidata has no colour statement for any. Also checked: Hedrick, *The Grapes of New York* (1908;
  Amos is there but with no colour), the INRAE and Italian (Vitis Grinzane) collections for Gamay Teinturier
  Desbaillet-Garnier (only other Gamay teinturiers), Olmo's 1980 *California Agriculture* article for Olmo F 2-7 (not
  described). USDA GRIN's descriptor pages were down (test server only). No colour was guessed from a name ("Nero",
  "Teinturier") or from a species description (Riparia South Haven), so **none of the 50 gets a drawing**. Each of the
  50 now carries `berry_colour_search` (schema updated) listing where we looked, and the app says so under the "no
  picture" line. Data update from the same VIVC read: New York 10805 utilization is now "wine grape, table grape". VIVC
  lists the parents of most of these 50, but none is confirmed by DNA, and the app's parents line means DNA-confirmed,
  so they stay under "Pedigree as given". Script: `pipeline/src/colour_check_12dec.py`. The 50: Fresno x16,
  Arkansas x7, Elmer Swenson x5, Florida x4, New York x3, California x2, Seibel x2, and Amos, Nero Cappuccio, Dunstan
  210, Freiburg 147-66, Gamay Teinturier Desbaillet-Garnier, Ganzin 4, Geisenheim 6494 (the cross number behind Rondo),
  Herbemont d'Aurelles 1, Minnesota 1234, Olmo F 2-7, Riparia South Haven. Checked live on New York 10805.
- **Left over:** branch `grape-review` on GitHub (a temporary review page) could not be deleted from here; it can be
  deleted. The per-variety name search (`grape_image_search.py --name-search`) was at 530 of 1,369 grapes; new hits go
  through the same rules, and any new pick should be looked at before it ships.

## Second cloud session, part 4 (12 Dec, from about 12:50 UTC)

- **Renamed:** Hadoush renamed the repositories on 12 Dec: `hadoush86/Holo-Atlas` is now `hadoush86/Terroir-Atlas`
  (app at https://hadoush86.github.io/Terroir-Atlas/) and `Holo-Atlas-Tiles` is now `Terroir-Atlas-Tiles`. Set your
  remote: `git remote set-url origin https://github.com/hadoush86/Terroir-Atlas`. Scripts and the tile base URL use
  the new names (commit acbf71b).
- **Second Pages site for terrain (full quality, no downgrade):** `tools/tile_sites.py` splits tiles: the 559 in
  `pipeline/config/main_site_tiles.json` stay on the main site; every other baked tile goes to Terroir-Atlas-Tiles.
  The app picks the base per tile (`tileBase()` in `app/util.js`, list in `data/web/tile_sites.json`). Same origin
  (hadoush86.github.io), so no cross-origin issue and the service worker caches those tiles too. Deploy order:
  `tools/deploy_tiles.sh` first, then `tools/deploy_pages.sh`. Checked live: a new Chile tile's data loads from the
  second site in the app (ta-v8-6).
- **Portugal national tier:** DOC on all 30 Portuguese PDOs, from the IVV glossary ("DOC ou Denominação de Origem
  Controlada", DL 212/2004 art. 8 a)), www.ivv.gov.pt/glossario/, accessed 2026-12-12 (`pipeline/src/pt_tiers.py`,
  pages in `pipeline/raw/ivv/`, commit be9a9cc). PGIs left as they were.
- **Translations: done.** The remaining 837 single documents were translated offline with Argos (run with
  `ARGOS_CHUNK_TYPE=MINISBD`, because Argos's default sentence splitter, stanza, downloads from huggingface.co, which
  this workspace can't reach) and applied: 1,416 regions now show official texts (commit 860cab7, live in ta-v8-7).
- **Chianti Classico (Hadoush's decision):** the outline is now the union of the 8 municipalities that the Chianti
  Classico single document itself names (4 wholly, the others partly inside; legal zone 71,800 ha), copied from the
  Vin Santo del Chianti Classico record of the same dataset. The page says which communes are only partly inside.
  The oversized tile `it-chianti-classico` (161 km) was removed; its terrain, soil and climate figures are now
  computed on tile `t-it-0161` (`reuse_tiles.add_members`). Reproducible via `pipeline/src/boundary_overrides.py`
  (runs after `build_boundaries.py` in `pipeline/build_data.sh`). Live in ta-v8-7, checked on the page.
- **Grape photos:** Commons rate-limits this network to a few searches a minute, so a search per grape (1,386 without
  a photo) would take about two days. `pipeline/src/grape_image_search.py` reads each variety's own Commons category
  instead (Wikidata P373 categories, and categories under Commons' grape-variety parents). `grape_images.py` uses a
  category file only when its title names the variety, says it shows grapes, names no other variety and is not a
  drawing or book page; two ambiguous ones were left out by hand (Malvasia, Terret). Result: 12 drawings replaced by
  photos and 3 new photos (534 grapes with a picture, 411 photos). The per-variety name search keeps running with
  `--name-search` (it saves as it goes).
- **Terrain:** up to 8 bake workers (they mostly wait on downloads). New tiles are deployed to Terroir-Atlas-Tiles.
  Tiles built this session are not committed to git (they live on the tiles site and in the workspace); the
  main-site tiles stay in git as before.
- **Hosts this session:** reachable: argos-net.com, commons.wikimedia.org, www.wikidata.org, query.wikidata.org,
  ec.europa.eu, earth-search, Copernicus DEM and Sentinel S3, SoilGrids, TerraClimate, www.ivv.gov.pt,
  www.masaf.gov.it, www.gazzettaufficiale.it. Refused: upload.wikimedia.org, huggingface.co, overpass-api.de,
  assets.science.nasa.gov, playwright downloads (so the browser tests could not run here).

## Start here (for the Claude Code session, Monday 15 Dec)

Three cloud sessions worked on 12 Dec. The repository is now **hadoush86/Terroir-Atlas** (renamed from Holo-Atlas):
`git remote set-url origin https://github.com/hadoush86/Terroir-Atlas`, pull `feature/phase5-app`, then:

1. **Translations of official texts: done.** All 1,424 single documents are translated (cache committed in
   `pipeline/raw/specs_en/`); 1,416 regions show official texts. Croatian has no Argos model, so the 16 Croatian
   regions show the original text. When re-running `official_texts.py translate`, set `ARGOS_CHUNK_TYPE=MINISBD`
   if huggingface.co is not reachable.
2. **Grape pictures:** every picture was checked by eye on 12 Dec (part 5 above). 1,782 grapes: 366 real photos,
   142 illustrations of the named variety, 1,224 with a drawing in the variety's berry colour (standard
   bunch shape, captioned as an illustration; Hadoush's choice), 50 with no picture (no source gives their colour; where we looked is recorded per grape and shown in the app).
   Wrong pictures are listed in `pipeline/raw/commons/grape_images_rejected.json`. `grape_image_search.py
   --name-search` (slow on a rate-limited network; it saves as it goes) and `grape_drawings.py` feed
   `grape_images.py`; look at any new pick before shipping it.
3. **Terrain:** 983 of 1,025 tiles built and deployed at about 19:25 UTC on 12 Dec (main site 558, second site 425 =
   about 495 MB of its 950 MB), all at full quality with the same settings as
   before; 4 workers were still running in the cloud workspace. Whatever is built when that workspace stops is deployed.
   New tiles go to the second site (Terroir-Atlas-Tiles) automatically: run `tools/deploy_tiles.sh`, then
   `tools/deploy_pages.sh`. To continue: `bake_tiles.py --shard 0/1 --skip-vineyards --skip-tile cl-region-austral
   --worker N` with several workers (they wait on downloads, so 8 workers ran on 4 CPUs). `cl-region-austral` is
   still too large to bake in one go. The worker for tiles of 350 km and more was stopped by the workspace's memory limit on
   `ar-rio-negro` (780 km, over 12 GB); run the biggest tiles one at a time, with no other bake running.
4. **OSM vineyard layer** for tiles baked without it: `bake_tiles.py --refresh-vineyards` (needs overpass-api.de,
   which the cloud workspace could not reach on 12 Dec). It refreshes every tile whose meta has a `vineyards.error`,
   including the regions added to built tiles (they say so in `added_members`).
5. **Browser tests** (`tests/phase5.mjs`, `tests/smoke.mjs`, `tests/nogl.mjs`) still need Chromium (its download
   hosts were refused in the cloud workspace); run them on Monday. Also `node tests/version.mjs` and
   `.venv/bin/python tests/tile_codec_test.py`.
6. **Italian irrigation wording** still needs the MASAF disciplinari (7z archives; no 7z tool in the cloud workspace).

Decisions Hadoush made on 12 Dec:
- **Chianti Classico outline:** use the 8-commune outline (done in ta-v8-7, `pipeline/config/boundary_overrides.json`).
- **Second free GitHub Pages site** for the extra terrain tiles at full quality (done: Terroir-Atlas-Tiles).
- **Rename** both repositories to Terroir-Atlas and Terroir-Atlas-Tiles (done by Hadoush).

Still open: **Three.js trimming** needs an approved install of esbuild (npm) in the workspace that does it.

## Second cloud session, part 3 (12 Dec, about 11:15 to 12:40 UTC)

Live version now **`ta-v8-5`** (deployed about 12:35 UTC; checked live: service worker version, `countries.q.json`,
`grape_images/a.json`, and the Saint-Émilion Grand Cru page showing its grape roles and 46/55 hl/ha yields).
Commits on `feature/phase5-app`, in order: d9fb4cb, d8be12f, 5b8fb0a, 73c8fa6, f623a89, 182e34b, e3b2b51.

### Terrain: stopped for this session (d9fb4cb)

- Final count: **559 tiles, 2,165 of 3,140 regions with 3D terrain** (2,005 before 12 Dec). `data/web` is 585 MB;
  the deployed site is 781 MB, so about 120 MB (roughly 140 tiles at 0.85 MB) is left under the 900 MB bake cap.
- The bake workers were stopped on purpose to leave room for the translations. The last worker was stuck on
  `cl-region-austral` (about 1,950 km long; it never finished); it was stopped and its partial tile deleted. That tile
  is too large for one bake and should be split or skipped by the next session.
- Waiting: **467 planned tiles for 490 regions**: GR 109, IT 91, AR 68, FR 67, CL 27, DE 26, NL 12, RO 9, PT 8,
  ZA 7, BR 6, MD 5, HU 5, CY 4, DK 4, SI 3, AT 2, BG 2, CZ 2, SK 1, plus 9 tiles for 32 broad PGI-type areas.
  Resume with the same command as in "Start here" step 3; it continues in plan order and stops at the cap.
- CHECK: the Quillón outline (`cl-quillon`, Itata) has a stray part near Santiago (lon −70.61 to −70.44,
  lat −33.57 to −33.49). Not changed; needs the official Decreto 464 description.

### Heavy first load, audit item 12 (d8be12f)

- Country outlines: `data/web/countries.q.json`, the same coordinates as `countries.geojson` stored as integer
  deltas (exact, because the outlines were already rounded to 3 decimals). 321 → 184 kB gzipped. Built by
  `countries_q()` in `pipeline/src/build_web.py`, decoded by `decodeCountries()` in `app/globe.js`, checked point by
  point by `tests/countries_q_test.mjs` (56,877 points, no difference).
- Grape pictures list split by first letter: `data/web/grape_images/<letter>.json` (25 files) written by
  `grape_images.py` (`split_manifest()`, or `--split-only`); a grape page loads only its letter
  (`grapeBucket()` in `app/panel.js`). `grape_images.json` stays as the full list for the pipeline.
- Service worker (`sw.js`): app code is fetched fresh at install; the first-view files (three.js, controls, icon,
  outlines, region list, globe image) are cached from the browser's own cache, so they are not downloaded twice.
- Already lazy before today: `search.json` loads only when the search box gets focus, `facets.json` only in Explore.
- **Not done: trimming three.js** (tree-shaking with esbuild). Installing esbuild with npm was refused in this
  workspace; it needs an approved install. three.module.min.js is the largest file on first load.

### Wine-expert review: French rules from the official cahiers des charges (5b8fb0a, 73c8fa6, f623a89, e3b2b51)

Source: every registered French wine PDO's cahier des charges, as attached to its eAmbrosia record (European
Commission, ec.europa.eu, accessed 12 Dec). `pipeline/src/fetch_fr_cahiers.py` downloads them (365 cahiers) into
`pipeline/raw/fr_cahiers/` (gitignored); `pipeline/src/fr_cahier_rules.py` reads them and writes the data;
`pipeline/build_data.sh` runs it before `rule_notes.py`. Schema fields added in `schema/region.schema.json`.

- **Yields (127 PDOs):** base (rendement) and ceiling (rendement butoir) per wine, in `styles.rules.yields` with
  `yields_source`. Example: Saint-Émilion Grand Cru 46 base, 55 ceiling (the reviewer was right that 55 is the
  ceiling); Pauillac 57/63; Chambertin 42/49. A yield is written only when the old figure (Candiago) is one of the
  parsed numbers; 7 PDOs disagree and were left as they were: Haut-Montravel, Roussette du Bugey, La Livinière,
  Boutenac, Bourgueil, Crémant du Jura, Estaing.
- **Grape roles (166 PDOs):** principal, complementary and accessory varieties per wine (`grapes.roles`), the
  French proportion rules in the expert view (`grapes.proportion_rules`), and permitted varieties the cahier does not
  name in a role listed as "role not read from this cahier". Example: Chambertin red, Pinot noir principal with
  Chardonnay, Pinot blanc and Pinot gris accessory.
- **Irrigation (188 PDOs):** "prohibited" or "may be authorised in dry years (art. D. 645-5)" (`irrigation_rule`).
  3 PDOs disagree with the old data and were left: Coteaux du Giennois, Floc de Gascogne, Muscat de Rivesaltes.
- **Safety checks:** eAmbrosia sometimes attaches another AOC's cahier (Saint-Émilion's record carries the
  Saint-Émilion Grand Cru cahier), so a cahier is used only when its own title names the region. Skipped for that
  reason: Cabernet de Saumur, Anjou Brissac, Pouilly-sur-Loire, Saint-Émilion, Cabernet d'Anjou, Rosé d'Anjou,
  Duché d'Uzès and all 51 Alsace grands crus (their cahier has no title name to check).
- Every value says which cahier version it comes from ("homologated by decree of …; later amendments may change
  these figures"), because the attached versions date mostly from 2011.
- Not parsed (data left as it was): Bordeaux and Sauternes (no matching sentence; Bordeaux keeps its rule note),
  Châteauneuf-du-Pape roles (flat list in its cahier; its yield 35/35 and D. 645-5 irrigation were read), Chablis
  and Champagne yields (irrigation prohibited was read).
- **Saint-Émilion Grand Cru (E6):** a rule note says it is an AOC of its own, separate from the Saint-Émilion
  classification, and that "grand cru classé" and "premier grand cru classé" (A and B) are reserved for estates in
  the official classification approved by joint ministerial order on INAO's proposal (cahier PDO-FR-A0993,
  decree 2011-1779). `pipeline/config/rule_notes.json`.
- Panel: a "Grape roles" list under the grape list, a "Yield" row with base and ceiling per wine, and each source
  document listed once.

### Review items still open

- E1/E2 already done earlier on 12 Dec: PDO labels (AOC/AOP), Burgundy premier cru climats, all 40 Chablis premier
  cru climats, "Les Petis Monts" (INAO's own spelling, kept with a note).
- E2: grand crus as a tier linked to their village; Corton lieux-dits.
- E3: Bordeaux VIFA caps and Bordeaux and Sauternes roles (their cahiers did not parse); Italian roles and
  percentages (Chianti Classico 80 % Sangiovese) need the MASAF disciplinari, which come as 7z archives that this
  workspace could not open (installing py7zr was refused). Italian irrigation wording waits on the same files.
- E4: Tokaj yields by wine type; Alsace grand cru yields and roles.
- E5: Chianti Classico outline: Hadoush's decision (see Open decisions).
- E6: Sauternes 1855 and Barsac; Port categories and grading; nesting Médoc, Haut-Médoc and Pauillac under Bordeaux.
- E7: Brazil (Vale dos Vinhedos rules); altitude for Mendoza and the other Argentine areas comes with their terrain
  tiles (68 Argentine tiles still waiting).
- E8: cool night index, dryness index and diurnal range need TerraClimate minimum and maximum temperatures fetched
  again (only the means are kept); class names for Jones and Huglin.
- Additions 6 to 12 and the map note on the USA, Spain, Australia and Israel: not started.

## Second cloud session, part 2 (12 Dec, about 09:40 to 11:15 (bakes continuing) UTC)

Hadoush's rule kept throughout: no invented data. Every new value cites its source, licence and access date on the
page (expert view); where a source could not be read, the data was left as it was and the gap is listed below.

### Data from official, openly licensed sources (all live in `ta-v8-3`)

| What | Regions | Source and licence | Files |
|---|---|---|---|
| Georgia: wine types, sugar, per-variety yields, wine per tonne, minimum alcohol, method | 33 | National Wine Agency specifications (English; Georgian for Obcha, Lechkhumi, Racha, Sazanos Otskhanuri); UK GI register copy (DEFRA, OGL v3.0) cited for the 18 wines it lists | `data/regions/ge-*.json`, `app/panel.js` (commit 3d569f8) |
| France: Burgundy and Chablis premier cru climats read "Premier cru climat", the 7 Chablis Grand Cru climats "Grand cru climat" (legal level DGC kept); Chablis premier cru lists all 40 climats; "Les Petis Monts" checked (INAO's spelling, kept with a note) | 668 + 7 | INAO product register, www.inao.gouv.fr, Licence Ouverte / etalab-2.0 | `data/regions/fr-*.json`, `app/panel.js` (22f3347) |
| Italy: national tier DOCG or DOC | all 411 DOPs (79 DOCG) | MASAF "Elenco alfabetico dei vini DOP italiani", www.masaf.gov.it, texts CC BY 3.0 IT / 4.0 per the site's legal notes | `pipeline/src/it_tiers.py`, `pipeline/raw/masaf/elenco_vini_dop.*` (06c6dee) |
| Austria: DAC areas | 18 | RIS, the DAC regulations in force (www.ris.bka.gv.at); official texts are free of copyright under § 7 UrhG | `pipeline/src/at_dac.py`, `pipeline/raw/ris/dac_in_force_2026-12-12.json` (f4187fb) |
| Chile: label terms Andes / Entre Cordilleras / Costa | 82 | Decreto 464 art. 5 bis, consolidated text (BCN, 14 Jul 2026) | `pipeline/src/cl_terms.py` (15641d1) |
| Chile: creation years | 103 | Decreto 464: an amending decree's year no longer shows as the creation year; unsourced years use the schema's unknown form | `pipeline/src/cl_decreto464.py` (6bfec0e, 5600e8d) |
| Bordeaux: vine density and yields with their conditions | 1 | EU single document PDO-FR-A0821-AM01 (eAmbrosia, Ares(2013)3756484): 4,000 vines/ha for vines planted from 1 Aug 2008 (3,300 allowed with rows up to 3 m); yields white 67 (ceiling 77), rosé 62 (72), red 60 (68, or 64 below 4,000 vines/ha) hl/ha | `pipeline/config/rule_notes.json`, `pipeline/src/rule_notes.py`, `pipeline/raw/sd_check/` (265fa61) |
| Mosel must weights | 1 | Single document, section 5.1.2: Kabinett 73 °Oe for every variety except Elbling (70), Spätlese 80, Auslese 88 for Riesling. Data already matched; the label now says which varieties the 73 covers | (6bfec0e) |
| Bannockburn (Köppen) | 83 regions get the note | Shows when a Köppen D type is C under Köppen's original −3 °C rule (Bannockburn: July mean −0.2 °C). Data unchanged | `app/panel.js` `koppenBorder` (0b59abf) |

The panel shows the national tier first when it has a source (`national_tier_source`), e.g. "DOCG (EU PDO)", and
Chile's label term under the classification (`classification.label_term`, added to `schema/region.schema.json`).
`pipeline/build_data.sh` runs the new steps after `fr_tiers`: `it_tiers.py`, `at_dac.py`, `cl_terms.py`, and
`rule_notes.py` before `apply_content`. All region files validate against the schema (0 errors).

### CHECK items still unverified

- **Italian irrigation wording:** the MASAF disciplinari come as 7z archives (downloaded to `/tmp`, not kept); the
  workspace had no 7z tool and installing `py7zr` was not allowed. Data left as it was.
- **Portugal national tiers (IVV):** www.ivv.gov.pt answered 404 on its home page; not checked. All 30 Portuguese PDOs
  are most likely DOC, but that is not written into the data.
- **EUR-Lex** (sweetness terms, yields, Official Journal single documents): every scripted request got a robot
  check, so it was not used. The eAmbrosia API on ec.europa.eu was used instead where it had the document.
- **INAO open data on data.gouv.fr** (French tiers, commune lists): the connection was reset every time. French
  tiers came from www.inao.gouv.fr instead (above); commune-list checks of municipal outlines not done.
- **Bordeaux amendments of 2021, 2022 and 2026** in the Official Journal could not be read (EUR-Lex); amendments AM05
  and AM09 on eAmbrosia did not change the single document.
- **Méditerranée IGP outline:** its boundary in the data is an approximation that covers Corsica only (tier
  "approx"); the real IGP is much larger. It now shows on the Corsica tile because of that outline. Worth replacing.
- Grape roles with percentages (E3), Burgundy VIFA and accessory grapes: need the cahiers des charges (Légifrance
  answered 403).

### Terrain

**Smaller files, same data (Hadoush said yes, 12 Dec 10:17 UTC).** Every tile was re-encoded without changing a
single value:
- Heights: stored as the residual of the MED predictor (the one in JPEG-LS: left, up and up-left neighbours),
  zigzag-mapped, in lossless WebP (R = low byte, G = high byte). `meta.json` has `"height_predictor": "med"`; tiles
  without it keep the plain `R*256 + G` form, and the app reads both (`decodeHeights` in `app/util.js`). 5 to 11 %
  smaller on large tiles (Mosel 4,155 → 3,699 kB).
- Soil and vineyard layers: exact palette PNGs (35 to 40 % smaller).
- Checked: Python and the browser decoder give identical heights on Mosel, Champagne and an Italian tile (0
  mismatches in 7 million cells); `tests/tile_codec_test.py` covers it. Satellite images were not touched (AVIF gave
  no gain at the same quality).
- Code: `pipeline/src/tile_codec.py` (encoder, decoder, palette writer), `pipeline/src/repack_tiles.py` (re-encodes
  baked tiles in place, idempotent), `bake_tiles.py` and `build_web.py` write the new form directly.
- Total: 528 tiles re-encoded, heights + soil + vineyard files 300 → 271 MB; the deployed site is 743 MB with 528 tiles (it was about 719 MB with 483 tiles before).

**Reuse of built tiles.** `pipeline/src/reuse_tiles.py` adds a waiting region to a built tile when its whole outline
lies inside the tile, at least 1 km from the edge, and the tile's grid is at least as fine as its planned tile would
get (no loss of resolution). Its terrain, soil and climate figures are computed on that tile from the same sources
as a bake (TerraClimate, CHELSA in complex terrain, SoilGrids). The tile's OSM vineyard layer was drawn for its first
members only, so added regions say "vineyard layer to be refreshed" (`added_members` in `meta.json`).
Result: 21 regions on 16 built tiles (for example Steirerland on Steiermark, Terre Siciliane on Sicilia, Salento on Negroamaro di Terra d'Otranto, Benevento and Dugenta on an existing Campania tile, Maltese Islands, Península de Setúbal, English Regional, Welsh Regional); 18 planned tiles dropped (`pipeline/raw/reuse_assign.json`). The earlier estimate of ~150 regions counted regions without the resolution and edge rules; with them only
21 qualify. `build_web.py` now also maps regions to tiles from each tile's own member list.

**New tiles.** `plan_tiles.py --add-uncovered` made an incremental plan (keeps the 483 tiles, adds 561, appellations
first: GE, CH, CL, AR, ZA, BR, MD, IT, then broad PGI-type areas). `bake_tiles.py` gained `--max-site-mb` (stops at the
size cap) and `--skip-vineyards` (Overpass was unreachable, so tiles are baked without the OSM vineyard layer and
marked for `--refresh-vineyards`). Copernicus GLO-30's public release has no tiles on the Armenian and Azerbaijani
borders (N41 E044, N41 E045), which made three Georgian tiles read as sea level; `bake.py` now fills such gaps from
GLO-90 and `bake_tiles.py` refuses to bake a flat tile where the DEM has no data. The flat tiles were never committed.

Terrain status at 11:15 UTC: **528 tiles, 2,135 regions with 3D terrain** (live in ta-v8-3; 2,005 before today).
New today: 46 tiles (all of Georgia's waiting tiles, Switzerland, the first Chilean areas) plus the 21 reused regions.
Waiting: 494 planned tiles for 517 regions (GR 110, IT 96, AR 70, FR 67, CL 54, DE 26, NL 12, RO 9, PT 8, ZA 7, BR 7,
MD 5, HU 5, CY 4, DK 4, SI 3, AT 2, BG 2, CZ 2, SK 1). Room left under the 950 MB limit: about 200 MB, so roughly 230
more tiles at about 0.85 MB each; bakes stop at `--max-site-mb 900` to keep 50 MB for data growth (translations).
The rest (about 260 tiles, about 280 regions, mostly the broad PGI-type areas at the end of the plan) need the open
decision on a second GitHub Pages site. Bakes in this session continue in plan order; the "Terrain progress" line
at the end of this note says where they stopped.

Known duplicates: the Ticino DOC has three region records with the same outline (Bianco, Rosso, Rosato del Ticino)
and each got its own tile before reuse could catch it (about 2 MB). A later clean-up can keep one tile and list the
other two as members (`reuse_tiles.py` logic, same grid).

### Hosts in this cloud workspace (12 Dec)

Reachable: www.masaf.gov.it, www.ris.bka.gv.at, ec.europa.eu (eAmbrosia API), www.inao.gouv.fr,
www.gesetze-im-internet.de, copernicus-dem-30m / -90m S3, earth-search.aws.element84.com, files.isric.org,
thredds.northwestknowledge.net. Refused or not working: extranet.inao.gouv.fr, overpass-api.de (connection closes),
overpass.kumi.systems, www.data.gouv.fr (connection reset), eur-lex.europa.eu (robot check), www.legifrance.gouv.fr
(403), www.ivv.gov.pt (404), www.vivc.de. commons.wikimedia.org, www.wikidata.org, query.wikidata.org and argos-net.com
were allowed at 09:35 UTC and work only in sessions started after that, which is why translations and grape photos
are left for the next session (the earlier note that they are refused is out of date).

## First cloud session (12 Dec, to about 09:10 UTC): blocked list as written then

Much of this list was done later the same day; see the sections above.

The cloud workspace that did this round cannot reach the official EU register, the satellite and terrain services or
the national legal sites (the network refuses those hosts). So these were not done here:

1. **Translations of official texts.** The translation cache in the repo holds 587 of 1,424 single documents; all 587
   are now applied (586 regions carry official texts, up from 153). The other ~837 need
   `pipeline/src/fetch_specs.py` (eAmbrosia, `ec.europa.eu`) and then `official_texts.py translate` and `apply`.
   `pipeline/raw/specs/` is gitignored and was not in the repo, so the fetch has to run again.
2. **Terrain bakes.** `data/tiles_plan.json` has 483 tiles, all baked. 650 regions with a map point have no tile:
   GR 111, IT 103, CL 77, AR 70, FR 69, DE 26, CH 21, NL 12, PT 9, RO 9, BR 7, ZA 7, GE 6, HU 5, MD 5, CY 4, DK 4,
   AT 3, SI 3, BG 2, CZ 2, BE 2, GB 2, SK 1, MT 1. An incremental plan that keeps the 483 tiles and adds 561 new ones
   was drafted (not committed; it is a small change to `plan_tiles.py`: plan only regions not yet covered).
   Baking needs earth-search.aws.element84.com, registry.opendata.aws, files.isric.org, overpass-api.de and the
   TerraClimate/CHELSA hosts. **Size warning:** tiles are ~1 MB each; the site is 719 MB now, so ~561 more tiles would
   pass the 950 MB limit in `tools/deploy_pages.sh`. Decide first: lower tile resolution, host tiles elsewhere, or bake
   only the most important regions.
3. **CHECK items and official-source additions** (national tiers from MASAF/Weinverordnung/DAC/IVV/INAO, grape roles
   with percentages, rules with conditions, Burgundy premier crus, Chablis climats, Mosel must weights, Bordeaux
   density, Chile Decreto 464, Bannockburn Köppen, "Les Petis Monts"): none verified, data left as it was.
4. **Browser tests** (`tests/phase5.mjs`, `tests/smoke.mjs`, new `tests/nogl.mjs`) need Chromium, which could not be
   downloaded here. Only syntax checks and a Node render of 125 region pages, 3 grape pages and the filter ran.
   Run all three before the next deploy.

## Done

- **Pending work:** 587 cached translations applied; translation cleanup (doubled bullets, Genache, "allows him/his",
  repeated words; colour words kept). Rest blocked, see above.
- **Must-fix 1, no WebGL:** every globe/controls/renderer call guarded, sheets render before the globe moves, a 2D
  background with a note, pins list. Test `tests/nogl.mjs` (WebGL stubbed, 503 on a region file, Retry).
- **Must-fix 2:** plain error with a Retry button, details to the console, status cleared at every route.
- **Must-fix 3:** Beginner region page leads with "At a glance" (what it is, colour, style, main grapes, Sommelier's
  note), then grapes, then terroir; modelled data and the official text folded. Expert order unchanged.
- **Part 1 A:** region names beside markers, top-level first, sub-appellations as you zoom (same level-of-detail rule
  as the markers), no overlap with country names or each other, only the current country's names when zoomed in.
- **Part 1 B:** wine-label entry effect (`app/entry.js`): clouds part, gold hand-lettered name, country beneath,
  seal with the stamp code and year (national creation year, else "EU since" the EU protection date; omitted when
  neither exists). 2.6 s, 1 s for regions opened before (localStorage `ta-seen`), any tap or key skips, off under
  reduced motion. Terrain now loads during the flight.
- **Part 1 C:** "‹ Country" button in the 3D toolbar goes to the region's country view.
- **Audit 4:** Köppen, Winkler, Huglin and growing-season classes in words, WRB soils in plain words (codes in
  tooltips); soil filter grouped into plain families.
- **Audit 5:** aspect only when mean slope > 5° and one direction leads by 8+ points; soil boilerplate removed; empty
  "Key rules" hidden; status tags and irrigation in words; duplicated names ("Tupungato Tupungato Valley") removed.
- **Audit 6:** translation cleanup (see above); Mosel "Steilstlagen" glossed. Original-text toggle kept.
- **Audit 7 / E3 names:** grapes shown under the specification's own names with the international name in brackets
  (`pipeline/src/spec_grape_names.py`, 1,064 EU PDOs, from Candiago et al. PDO_EU_id.csv). Fixes Ugni Blanc,
  Alvarinho, Grenache, Mourvèdre, Kövérszölö, Weißer Riesling etc.
- **Audit 8:** grape pages grouped by country name with counts, home country first, folded, "Show all" past 30;
  display names in title and crumb; Grapes crumb opens the filter; synonyms and parents title-cased.
- **Audit 9:** Back follows in-app history (entries stamped with depth), fallback one level up; search debounced
  120 ms, trigrams precomputed, grape synonym matches rank below regions, box cleared after a pick.
- **Audit 10:** failed fetches are no longer cached.
- **Audit 11:** two-tone focus ring; arrows/+/-/Enter on the map; country pins at globe level; 44 px chips and mode
  buttons; labels 12.5 px or more.
- **Audit 13:** phone sheet opens at half; handle tap goes peek, half, full.
- **Audit 14:** tour says "Pinch or scroll to zoom" with a zoom icon.
- **E1 (display only):** French EU PDOs all read AOC/AOP; Serbia and Albania read "Geographical indication (as
  protected in the UK register)" instead of PGI. National tiers themselves are blocked (see above).
- **E5:** Chianti Classico boundary flagged on its page (source lists 76 municipalities; Vin Santo del Chianti
  Classico lists 8). Other large municipal outlines worth checking: Monferrato, Barbera del Monferrato (and
  Superiore), Barbera d'Asti (all ~255 × 165 km).
- **E8 (part):** climate class names and the "unvalidated" label on the page. Cool night index, dryness index and
  diurnal range not added (need daily or tmin data processing from TerraClimate, not done here).
- **Map note:** the globe says the USA, Spain, Australia and Israel are left out by choice.

## Left

- Audit 12 (heavy first load): not started.
- E2, E4, E6, E7, additions 1-12: need official sources (blocked here) except where noted above.
- Grape roles for Bordeaux VIFA varieties and accessory grapes (E3): need the cahiers.
- Decide whether to replace the Chianti Classico outline with the 8-municipality union (same communes as Vin Santo
  del Chianti Classico) or wait for the official delimitation.

## More trusted sources (proposed 12 Dec, not yet used)

Picked for open licences and official issuers. None is fetched yet: the cloud workspace's network does not reach
these hosts unless they are allowed (or run from the Claude Code session on Hadoush's machine). Cite the source and
access date on every page that uses them, as now.

1. **EU Official Journal C series on EUR-Lex** (eur-lex.europa.eu). Publications of wine PDO/PGI registrations and
   amendments, with the single document in English (example: C/2025/201, Entre-Deux-Mers amendment PDO-FR-A0406-AM04:
   colour, sugar limits, varieties, yields per colour, area). Licence: CC BY 4.0 under Commission Decision 2011/833/EU
   as amended. Fixes: official English text where the translation cache has none (pending translations), style and
   sweetness (addition 3, with Regulation (EU) 2019/33 Annex III terms), yields per colour and conditions (E4,
   addition 4).
2. **INAO open data on data.gouv.fr** (Licence Ouverte / Open Licence 2.0). Datasets "Aires et produits AOC/AOP et
   IGP", "Référentiel des produits sous SIQO" and "Aires géographiques des AOC/AOP" (communes by INSEE code), beside
   the parcel delimitation already used. Fixes, to be confirmed against the files: French national tier and product
   names (addition 1, E1), Burgundy premier cru and Chablis climat names (E2, addition 5, "Les Petis Monts" spelling),
   commune lists to check municipal outlines. Rules with conditions still need the cahiers (Journal officiel).
3. **UK GI register product specifications** (www.gov.uk, files on assets.publishing.service.gov.uk). English
   specifications, including Georgia's PDOs filed by the National Wine Agency (Khvanchkara: red, naturally
   semi-sweet, 30-45 g/l sugar, Aleksandrouli and Mujuretuli, 7 t/ha) and EU names such as Prosecco. Licence: Open
   Government Licence v3.0. Fixes: Georgia style and sweetness (E7, addition 8). For EU names the UK copy may be older
   than the current EU version, so use it only where EUR-Lex has nothing newer and show its date.

Not proposed: VIVC (JKI copyright, no open licence; ask JKI for permission first). Italy's disciplinari are official
acts and usable, but masaf.gov.it is blocked here; the Gazzetta Ufficiale texts are the fallback.

## Next session (handover, 12 Dec 09:10 UTC)

Hadoush allowed more sites in the workspace's Network access at about 09:06 UTC on 12 Dec; only sessions started after
that change can reach them. Start a new session and pick up in this order:

1. **Three new sources** (see "More trusted sources" above): eur-lex.europa.eu, www.data.gouv.fr,
   static.data.gouv.fr, www.gov.uk, assets.publishing.service.gov.uk. Cite source, licence and access date on each page.
2. **Translations** (~837 texts): ec.europa.eu. Run `pipeline/src/fetch_specs.py`, then
   `.venv/bin/python pipeline/src/official_texts.py translate` and `apply` (Argos models are installed offline).
3. **Terrain builds** (650 regions without a tile): earth-search.aws.element84.com, the Sentinel-2 asset host it
   returns (expected e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com), copernicus-dem-30m / -90m
   .s3.amazonaws.com, files.isric.org, overpass-api.de, thredds.northwestknowledge.net, os.zhdk.cloud.switch.ch.
   Plan only regions not yet covered, and mind the 950 MB Pages limit: bake the most important regions first.
4. **Wine-law CHECK items:** www.legifrance.gouv.fr, www.inao.gouv.fr, www.masaf.gov.it, www.gazzettaufficiale.it,
   www.gesetze-im-internet.de, www.ris.bka.gv.at, www.ivv.gov.pt, www.ivdp.pt, www.bcn.cl, wine.gov.ge.

If a host is still refused in the new session, note it here and leave that item for the Claude Code session on
Hadoush's machine. Run the browser tests before the next deploy, bump `VERSION` in sw.js, deploy with
`tools/deploy_pages.sh`. Decisions still open: Chianti Classico outline; how to fit more tiles under 950 MB.

## Second cloud session, part 1 (12 Dec, about 09:10 to 09:40 UTC)

**Deployed `ta-v8-2`.** New releases now take over without a manual refresh: the page reloads itself once when a new
service worker takes control (`controllerchange` in `app/main.js`), and checks for an update each time the tab comes
back into view. Only pages already running `ta-v8-2` or later do this, so a device still on `ta-v8-1` needs one refresh.
The version shows at the bottom of Settings ("…" button, top right). `tests/version.mjs` checks that `sw.js` VERSION and
`APP_VERSION` in `app/panel.js` match and that the auto-update code is there: bump both together.

Live recheck of the audit fixes (cloud browser, no WebGL, 1440 px wide). Worked: no-WebGL 2D fallback, Back button,
search ranking and clearing, Beginner page order, grape spec names with international name. Found broken and fixed,
then confirmed on the live `ta-v8-2`: home said "0 regions so far" without WebGL (now "2005 regions have 3D terrain on
devices that can show it"); breadcrumb unreadable over the map (now on a glass pill); map pins list kept the previous
country's regions after a search; Mosel said "No 3D terrain baked" without WebGL though it has a tile; long "Rules in
detail" labels pushed the sheet sideways; grape pages kept the old tab title or the slug. Not testable without WebGL:
3D entry effect, region labels, ‹ Country button, globe keyboard controls.

**Refused in this session:** argos-net.com (Argos language models, so no machine translation here), commons.wikimedia.org
and www.vivc.de (grape pictures), the download of Playwright's Chromium (so the browser tests did not run).
EUR-Lex answers every scripted request with a robot check, so it was not used; Légifrance returns 403.

**Official texts:** `fetch_specs.py` gained `--sd-only`, `--missing-translations` and `--shard i/n`. The single documents
for the 912 GIs without a translation were being downloaded into `pipeline/raw/specs/` (gitignored); a copy goes to
the project folder `terroir-atlas/specs-sd/` so a session that can reach argos-net.com can run
`official_texts.py translate` and `apply` without fetching again. Many French GIs have no single document on eAmbrosia.

**Grape pictures (request 12 Dec):** 531 of 1,782 grapes have a picture (396 photos, 135 Viala & Vermorel plates);
1,251 show the generic drawing. Best source: Wikimedia Commons. JKI, which runs VIVC, gave its field photos to Commons
under CC BY-SA 4.0 with a confirmed permission ticket (credit "www.vivc.de" and the JKI photographer); earlier searches
found 73 of them by VIVC number, and 381 grapes have a Commons category not yet searched for photos. The VIVC site
itself is JKI copyright with no open licence. Needs commons.wikimedia.org (and www.wikidata.org / query.wikidata.org)
allowed; images keep loading from upload.wikimedia.org in the reader's browser with the credit under each photo.

Terrain progress: 528 tiles at 11:15 UTC (ta-v8-3). Bakes running.

Terrain progress: stopped at 559 tiles, 12:05 UTC (ta-v8-5). Session part 3 ended 12:40 UTC.
