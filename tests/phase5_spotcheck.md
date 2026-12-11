# Phase 5: hand spot-check of 20 regions (lead wine authority)

Date: 2026-12-11. Each region's grape list, categories, climate, altitude, slope and soil were read from the shipped
data (`data/web/facets.json`, `data/regions/<id>.json`) and judged against the appellation rules and expert knowledge.
✓ = correct; ⚠ = correct per source but needs a caveat; ✗ = wrong, fixed in this phase.

| # | Region | Verdict | Notes |
|---|---|---|---|
| 1 | Barolo (IT) | ✓ | Nebbiolo only. GDD 1,665 (Winkler II, top edge); mean vineyard altitude 340 m, inside the disciplinare's 170–540 m. Creation year is null: DOC 1966, DOCG 1980 still need sourcing. |
| 2 | Chablis (FR) | ✓ | Chardonnay only; Winkler Ib (1,195); vineyards average 210 m; AOC 1938. |
| 3 | Mosel (DE) | ✓ | Long variety list is correct: German PDOs permit many varieties. Winkler Ia (988), Cfb. Mean slope 12.8° on a 30 m DEM understates the steepest sites (Calmont); the panel says so. |
| 4 | Douro (PT) | ⚠ | GDD 1,681 (III), Csa, vineyards average 383 m: plausible. The 106-variety list is as published, but 7 names are unresolved homonyms (Bastardo, Mourisco and others). |
| 5 | Central Otago (NZ) | ⚠ | NZ GIs set no variety rules, so the empty grape list is correct. **GDD 697** (CHELSA cross-check 693) falls below Winkler Ia only because of the monthly method. Published daily-data GDD for the region is higher. The caveat has been reworded in the filter sheet. |
| 6 | Pauillac (FR) | ✓ | Six Bordeaux varieties incl. Carménère and Cot (Malbec); vineyards average 19 m; AOC 1936. |
| 7 | Brunello di Montalcino (IT) | ✓ | Sangiovese only; Winkler III (1,913), Csa; vineyards average 283 m. |
| 8 | Hermitage (FR) | ✓ | Syrah, Marsanne, Roussanne; vineyards average 172 m. |
| 9 | Côte-Rôtie (FR) | ✓ | Syrah and Viognier; vineyard mean slope 16°, which fits the terraces. |
| 10 | Soave (IT) | ⚠ | Garganega and Trebbiano di Soave are present. The list also has 30+ varieties, including PIWIs, that are allowed only through the clause for minor "other varieties suitable for the province". So the **"permitted" list does not separate principal from minor varieties**; see Limitations. |
| 11 | Condrieu (FR) | ✓ | Viognier only; steep (mean slope 17.8°). |
| 12 | Champagne (FR) | ⚠ | Seven traditional varieties are correct for the 2021 snapshot. Voltis (2022 amendment) and Chardonnay Rose (2026) appear in the expert rules text but are not yet in the grape list. |
| 13 | Tokaj (HU) | ✓ | Furmint, Hárslevelű, Kabar, Kövérszőlő, Sárgamuskotály (Muscat blanc à petits grains), Zéta: exactly the six permitted varieties. |
| 14 | Santorini (GR) | ✓ | Assyrtiko, Athiri, Aidani plus permitted minor varieties; the "wine from raisined grapes" category covers Vinsanto. |
| 15 | Rheingau (DE) | ⚠ | Long list is correct for Germany; 8 names unresolved (homonyms such as Roter Traminer, which could be Gewürztraminer or Savagnin Rose). |
| 16 | Wachau (AT) | ✗ → ✓ | "Roter Vetliner" was unresolved because the source misspells it; now curated to Roter Veltliner (VIVC 12931). Grüner Veltliner present. |
| 17 | Stellenbosch (ZA) | ⚠ | Present via the UK GI register, which classes it as "PGI". Under South Africa's own Wine of Origin scheme it is a District. No centroid or grapes yet (Phase 4c). |
| 18 | Etna (IT) | ✗ → ✓ / ⚠ | "Vernaccia Di S. Giminiano" (a source misspelling) is now curated to Vernaccia di San Gimignano. "Minnella Bianca" is still unresolved. The list has the same provincial-list caveat as Soave. |
| 19 | Kindzmarauli (GE) | ⚠ | The UK register lists it as PGI; in Georgia it is an appellation of origin. No centroid yet (Phase 4c). |
| 20 | Vinho Verde (PT) | ✓ | Alvarinho, Loureiro, Arinto, Avesso, Azal, Trajadura present; 4 homonyms unresolved. |

### Found by the random-region test, not in the 20 above

- **Gochang bokbunja-ju (KR): ✗, removed.** It is a black-raspberry wine, listed in the UK "wines" register under the
  UK–Korea agreement. It is not grape wine under the OIV definition. It is now excluded by config (`non_grape_gis`) and
  recorded in `pipeline/regions_excluded_non_grape.json`. Korea's register status is back to `pending`. It was the
  register's only fruit wine.

### Limitations found (reported, not hidden)

1. **Principal vs minor varieties.** For Italian (and some other) PDOs, the permitted list includes the provincial
   "suitable varieties" allowed only as a small minority share. The grape filter therefore says "permitted by the rules",
   not "main grape". The principal/minor split needs the specification text, region by region.
2. **Monthly GDD** under-reads cool regions. A daily-data recalculation would need daily ERA5-Land, which is far
   heavier to fetch. The caveat is shown in the panel and the filter sheet.
3. **SoilGrids WRB classes** (mostly "Cambisols") are a 250 m model and say nothing about vineyard parent rock (e.g. Barolo
   marls, Côte-Rôtie schist). The panel says so; expert soil text exists only for content regions.
4. **No Argentine regions yet.** The country is listed, but the INV register of IG/DOC was not loaded (Phase 4c).
