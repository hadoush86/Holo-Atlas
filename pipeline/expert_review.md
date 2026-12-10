# Expert review checklist (lead wine authority sign-off)

No region or grape may be set to `completeness.phase = "complete"` or `expert_reviewed = true` until every item
below has been checked. Record the reviewer date in `completeness.reviewed_on`. Treat every entry as if it were going
to an MW examination board: accurate, precise, sourced, and free of marketing language.

## A. Sources and data hygiene
- [ ] Every fact group (`location`, `grapes`, `styles`, `soil`, `climate`, `topography`, `history`, `highlights`,
      `food`, `sommelier`) has at least one source with URL and access date.
- [ ] Legal facts (permitted varieties, yields, ageing, minimum alcohol, must weight) come from the **current**
      product specification (cahier des charges / disciplinare / Produktspezifikation / caderno de especificações /
      national regulation), not from a secondary summary. Check the latest amendment in eAmbrosia or the national
      register and record its date.
- [ ] Unknown values are `null` with a note. Nothing was inferred, "typical", or rounded from memory.
- [ ] Vineyard area, producer counts and plantings carry a year.
- [ ] Approximate boundaries are flagged `approx: true` and labelled as such in the UI.
- [ ] Tier order is respected: official > scholarly > reference > secondary. A secondary source is only used when no
      official source exists, and that fact is listed in `completeness.missing` for upgrade.

## B. Terminology and spelling
- [ ] Classification level exactly as written in law: AOC/AOP, IGP, VdF; DOCG, DOC, IGT; DOP/IG (Portugal: DOC, IGP,
      "Vinho Regional"); Qualitätswein, Prädikatswein, Landwein; DAC; Grosse Lage / Erste Lage (VDP: private, mark as
      such); Grand Cru / Premier Cru (Burgundy climats vs Bordeaux classifications vs Alsace vs Champagne échelle — never
      conflate); WO region / district / ward; NZ GI; Chilean DO region / subregion / zone / area; VQA DVA; Argentine IG / DOC.
- [ ] Local spelling with correct diacritics and capitalisation: Grüner Veltliner, Blaufränkisch, Kékfrankos,
      Graševina, Fernão Pires, Encruzado, Nerello Mascalese, Côte-Rôtie, Châteauneuf-du-Pape, Rkatsiteli (რქაწითელი),
      Saperavi (საფერავი), Xinomavro (Ξινόμαυρο), Assyrtiko (Ασύρτικο), Furmint, Hárslevelű, Tokaji Aszú.
- [ ] Greek, Cyrillic, Georgian, Armenian, Hebrew, Arabic and CJK names keep the original script in `name.local`.
      Any romanisation follows ELOT 743 / ISO 843 (Greek), the Bulgarian Streamlined System, KA national (Georgian),
      or the form given in the register, and is marked `translit`.
- [ ] German terms: Prädikat levels (Kabinett, Spätlese, Auslese, Beerenauslese, Trockenbeerenauslese, Eiswein) with
      the minimum Oechsle **per Anbaugebiet and variety** (they differ by region); trocken / halbtrocken / feinherb
      (feinherb is not legally defined); Grosses Gewächs (VDP) vs Grosse Lage; 2021 Weingesetz pyramid
      (Gutswein, Ortswein, Erste Lage, Grosse Lage). Do not mix VDP rules with state law.
- [ ] Austrian KMW (Klosterneuburger Mostwaage), DAC Gebietswein / Ortswein / Riedenwein tiers, "Ried" naming.
- [ ] Italian Riserva / Superiore / Classico, which differ for each disciplinare. Never generalise ageing.
- [ ] Portuguese Reserva / Grande Reserva / Garrafeira (Portugal's own rules, not Spain's), Port categories
      (Ruby, Tawny, Reserve, LBV, Vintage, Colheita, aged tawny with indication of age), Madeira (Frasqueira/Vintage,
      age indications, variety rules).
- [ ] Hungarian Tokaj: Aszú (from the 2013 vintage minimum 120 g/L residual sugar; the 3- and 4-puttonyos
      categories were abolished, 5 and 6 puttonyos may still be stated), Eszencia, Szamorodni (édes/száraz), Fordítás, Máslás. Mention the Slovak
      Tokaj PDO (Vinohradnícka oblasť Tokaj) neutrally.
- [ ] Sparkling terms: Brut Nature (0–3 g/L), Extra Brut (0–6), Brut (0–12), Extra Dry (12–17), Sec / Dry (17–32),
      Demi-Sec (32–50), Doux (>50), per Reg. (EU) 2019/33. Blanc de Blancs / Blanc de Noirs, millésime,
      Crémant rules (whole-bunch pressing, 9 months on lees).
- [ ] Alsace: Vendanges Tardives / Sélection de Grains Nobles, which have per-variety must-weight minimums.

## C. Myth check: do not repeat these
- [ ] "Chablis soils are all Kimmeridgian." No: Chablis and the Premiers/Grands Crus sit largely on Kimmeridgian
      marl and limestone, but Petit Chablis is mostly on Portlandian (Tithonian) limestone. Cite the geology source.
- [ ] "Shiraz comes from Shiraz (Iran)." No: DNA profiling (Bowers et al. 1999) shows Syrah is a natural cross of
      Dureza × Mondeuse Blanche from the northern Rhône / Isère–Savoie area.
- [ ] "Minerality comes straight from the soil." No: plants absorb ions, not rock flavour. Perceived "minerality" is
      linked in research to acidity, reductive sulfur compounds, low fruit intensity and other factors; the link to soil
      is not established. Say that experts disagree and cite the research.
- [ ] "Zinfandel is American." It is Croatian (Crljenak Kaštelanski / Tribidrag); Primitivo is the same variety.
- [ ] "Pinot Grigio and Pinot Gris are different grapes." Same variety, colour mutation of Pinot; the names indicate
      style convention only.
- [ ] "Old vines = better" or "volcanic = mineral" stated as fact. Only claim what sources support.
- [ ] "Carmenère was rediscovered in Chile in 1994 having been mistaken for Merlot." True; check date and source
      (Jean-Michel Boursiquot, 1994).
- [ ] "Tannat originates in Uruguay." No: it is from South-West France (Madiran); Uruguay adopted it from the 1870s.
- [ ] "Malbec is Argentine." No: it originated in South-West France (Cahors, as Côt), with parents Prunelard ×
      Magdeleine Noire des Charentes.
- [ ] "Riesling = Welschriesling / Graševina / Olaszrizling." No: Welschriesling is unrelated. **VIVC's synonym list
      for Riesling Weiss includes historical misattributions (e.g. GRASEVINA); curate synonyms and never import VIVC
      synonyms wholesale without review.**
- [ ] "Champagne was invented by Dom Pérignon" or "the méthode champenoise is named after him." No.
- [ ] "Ice wine can be made anywhere grapes freeze." Legal definitions differ: VQA requires natural freezing at
      −8 °C or lower; German Eiswein requires harvest while frozen and BA-level must weight; freeze concentration
      (cryoextraction) does not qualify.
- [ ] Altitude claims: quote the actual vineyard range from the bake or an official source, not the highest single plot.

## D. Laws current as of review
- [ ] Check the latest amendment of each specification (eAmbrosia publication date) and quote the rule from it.
- [ ] Recent changes to watch: German Weingesetz reform (2021 onward, Gutswein/Ortswein/Lage pyramid, *Ursprungsgebiete*);
      Austrian DAC additions (e.g. Wachau DAC 2020, Rosalia, Carnuntum, Ruster Ausbruch, Thermenregion 2023);
      Italian DOC/DOCG changes (e.g. Prosecco Rosé 2020, UGA/MGA sub-zones); Bordeaux grape trial
      varieties (2021: Arinarnoa, Castets, Marselan, Touriga Nacional, Alvarinho, Liliorila); Burgundy
      (Bourgogne Côte d'Or 2017); Champagne (Voltis, a disease-resistant variety, authorised as trial 2022);
      Chianti Classico UGA (approved 2021); Tokaj rules (2013); NZ GI register updates.
- [ ] Note any rule under consultation (applied/published status in eAmbrosia) as pending, not in force.

## E. Synonyms and cross-links
- [ ] Synonyms match VIVC after curation (e.g. Tinta Roriz / Aragonez = Tempranillo Tinto; Cannonau = Garnacha /
      Grenache; Kékfrankos = Blaufränkisch = Lemberger; Primitivo = Tribidrag = Zinfandel; Mazuelo/Carignan;
      Monastrell / Mourvèdre / Mataró; Spätburgunder = Pinot Noir; Ugni Blanc = Trebbiano Toscano).
- [ ] Every grape named in a region exists in the encyclopedia, and the grape lists the region back.
- [ ] Spanish-, US- and Australian-origin varieties show their true origin, and only non-excluded growing regions.

## F. Sommelier layer
- [ ] Tasting profile describes the **typical** wine, uses WSET L4 SAT scale words, and is backed by sources.
- [ ] Blind-tasting markers compare like with like and name the decisive structural clue (acid, alcohol, phenolics,
      oak signature, pyrazine, TDN, rotundone, botrytis, flor, etc.).
- [ ] Vintage charts come only from a named published source; vintages without a source are left out.
- [ ] Label decoder covers every legal term in the specification(s), in the original language and English.
- [ ] Pairings name the mechanism (acid, tannin, fat, salt, sweetness, umami).
- [ ] The sommelier's note is 2–3 factual sentences with no marketing language, and the beginner version is plain.

## Sign-off log
| Date | Item (region/grape id) | Reviewer role | Result | Notes |
|---|---|---|---|---|
