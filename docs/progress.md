# Terroir Atlas: progress on the 12 December 2026 requests

Kept current as work lands on `feature/phase5-app`. The full request list is `requests-2026-12-12.md` in the project
folder (summarised here by its own numbering). Version deployed with this work: `ta-v8-2` (12 Dec, about 09:35 UTC).

## Blocked in the cloud workspace (needs the Claude Code session on Hadoush's machine)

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

## Second cloud session (12 Dec, from about 09:10 UTC)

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
and www.vivc.de (grape pictures), objects.githubusercontent download host for Playwright's Chromium (browser tests).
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
