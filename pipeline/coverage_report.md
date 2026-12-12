# Coverage report

Generated 2026-12-12 05:42 UTC by `pipeline/src/build_countries.py`.

## Method

- **OIV basis:** OIV Statistical Database, *Wine — Production* and *Vineyard — Surface Area*, all countries, 1995–2025, exported 2026-12-10 from https://www.oiv.int/what-we-do/data-discovery-report (Power BI *Export data*). A country is in scope if OIV records a positive value for either variable in any year.
- **Brief minimum list** (section 3) is added on top. **Only the USA, Spain, Australia and Israel (and their territories) may be excluded.** The build fails if any other in-scope country is missing, or if a US/ES/AU record exists.
- OIV *vineyard surface area* includes table-grape and drying-grape vineyards. Countries with vineyard area but no wine production are kept as `viticulture_only`: listed and shown, without wine regions.
- **Status values:** `wine` (OIV wine production recorded) · `wine_unverified` (named in the brief, OIV shows no wine production; national source to attach) · `viticulture_only` · `historical_wine` (Iran).

## Result

- In-scope countries: **110** · missing: **0**  · US/ES/AU records present: **0** 
- OIV countries with positive values: 101 (incl. excluded: ['AU', 'ES', 'IL', 'US'])
- **Check: PASS**

| Status | Count |
|---|---|
| `historical_wine` | 1 |
| `viticulture_only` | 11 |
| `wine` | 98 |

## Countries

| ISO | Country | Local name | Status | OIV wine prod. (1000 hl) | OIV vineyard (ha) | In brief | Region register | Notes |
|---|---|---|---|---|---|---|---|---|
| AF | Afghanistan | افغانستان | `viticulture_only` | — | 103,789 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| AL | Albania | Shqipëria | `wine` | 223 (2024) | 9,417 (2025) | yes | `official_partial` |  |
| DZ | Algeria | الجزائر | `wine` | 180 (2024) | 67,541 (2025) | yes | `pending` |  |
| AR | Argentina | Argentina | `wine` | 10,772 (2025) | 196,220 (2025) | yes | `official_loaded` | 119 I.G. and 2 D.O.C. (Luján de Cuyo, San Rafael) under Ley 25.163. Boundaries and per-IG varieties pending. |
| AM | Armenia | Հայաստան | `wine` | 127 (2024) | 15,463 (2025) | yes | `pending` |  |
| AT | Austria | Österreich | `wine` | 2,532 (2025) | 43,773 (2025) | yes | `official_loaded` |  |
| AZ | Azerbaijan | Azərbaycan | `wine` | 101 (2024) | 14,865 (2025) | yes | `pending` |  |
| BH | Bahrain | البحرين | `viticulture_only` | — | 54 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| BY | Belarus | Беларусь | `wine` | 304 (2024) | 9,059 (2025) | yes | `pending` |  |
| BE | Belgium | België / Belgique / Belgien | `wine` | 21 (2025) | 891 (2025) | yes | `official_loaded` |  |
| BO | Bolivia | Bolivia | `wine` | 82 (2025) | 3,739 (2025) | yes | `pending` |  |
| BA | Bosnia and Herzegovina | Босна и Херцеговина / Bosna i Hercegovina | `wine` | 67 (2024) | 3,419 (2025) | yes | `pending` |  |
| BR | Brazil | Brasil | `wine` | 2,826 (2025) | 90,708 (2025) | yes | `official_loaded` | 13 wine geographical indications (10 IP, 3 DO), found by reading all 173 INPI technical sheets. Outlines from IBGE municipal and district limits; authorised varieties from each Caderno de Especificações Técnicas. |
| BG | Bulgaria | България | `wine` | 639 (2025) | 57,660 (2025) | yes | `official_loaded` |  |
| KH | Cambodia | កម្ពុជា | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Prasat Phnom Banan winery, Battambang. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| CA | Canada | Canada | `wine` | 645 (2025) | 9,505 (2025) | yes | `official_partial` |  |
| CL | Chile | Chile | `wine` | 8,386 (2025) | 153,561 (2025) | yes | `official_loaded` | 6 wine regions, subregions, zones and areas, the Rapa Nui area and the special DO Secano Interior; the 61 Chilean GIs in the UK register are attached to their decree units. |
| CN | China | 中华人民共和国 | `wine` | 2,161 (2025) | 733,493 (2025) | yes | `official_partial` |  |
| CO | Colombia | Colombia | `wine` | 25 (2025) | 3,228 (2025) | yes | `pending` |  |
| HR | Croatia | Hrvatska | `wine` | 699 (2025) | 21,433 (2025) | yes | `official_loaded` |  |
| CU | Cuba | Cuba | `wine` | 132 (2025) | 1,551 (2025) | yes | `pending` |  |
| CY | Cyprus | Κύπρος / Kıbrıs | `wine` | 60 (2025) | 6,935 (2025) | yes | `official_loaded` |  |
| CZ | Czech Republic | Česko | `wine` | 634 (2025) | 17,304 (2025) | yes | `official_loaded` |  |
| DK | Denmark | Danmark | `wine` | 1 (2024) | — | yes | `official_loaded` |  |
| DO | Dominican Republic | República Dominicana | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Ocoa Bay winery, Azua province. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| EC | Ecuador | Ecuador | `wine` | — | 84 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Dos Hemisferios (Guayas coast) and other vineyards. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| EG | Egypt | مصر | `wine` | 52 (2024) | 86,084 (2025) | yes | `none_exists` |  |
| EE | Estonia | Eesti | `wine` | 10 (2025) | — | yes | `none_exists` |  |
| ET | Ethiopia | ኢትዮጵያ | `wine` | 4 (2024) | 2,607 (2025) | yes | `pending` |  |
| FR | France | France | `wine` | 36,079 (2025) | 740,231 (2025) | yes | `official_loaded` |  |
| PF | French Polynesia | Polynésie française | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Vin de Tahiti (Domaine Dominique Auroy), Rangiroa. Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; overseas, shown with FR |
| GE | Georgia | საქართველო | `wine` | 2,562 (2025) | 49,570 (2025) | yes | `official_loaded` | 33 appellations of origin (Sakpatenti Nos. 1-5, 787-799, 975-987, 989-990; No. 988 is not on the list). The 18 also protected in the UK are attached to their entries. Locations are approximate (village hulls or points from the product specifications). |
| DE | Germany | Deutschland | `wine` | 7,550 (2025) | 101,965 (2025) | yes | `official_loaded` |  |
| GR | Greece | Ελλάδα | `wine` | 1,618 (2025) | 92,833 (2025) | yes | `official_loaded` |  |
| GD | Grenada | Grenada | `viticulture_only` | — | 2,976 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| GT | Guatemala | Guatemala | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Château DeFay, near Antigua Guatemala. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| HN | Honduras | Honduras | `viticulture_only` | — | 41 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| HU | Hungary | Magyarország | `wine` | 2,544 (2025) | 57,619 (2025) | yes | `official_loaded` |  |
| IN | India | भारत / India | `wine` | 181 (2024) | 197,181 (2025) | yes | `pending` |  |
| ID | Indonesia | Indonesia | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Hatten Wines, Bali (vineyards in north Bali). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| IR | Iran | ایران | `historical_wine` | — | 128,221 (2025) | yes | `pending` | Brief: historical viticulture only. OIV records a large vineyard area (table and dried grapes); commercial wine production is prohibited under current law. |
| IQ | Iraq | العراق / Iraq | `wine` | — | 16,951 (2025) | yes | `none_exists` | OIV records no wine production. Grape wine is made today by named producers: Small producers in the Kurdistan Region (e.g. Shaqlawa). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| IE | Ireland | Ireland / Éire | `wine` | — | — | yes | `none_exists` | OIV records no wine production. Grape wine is made today by named producers: Lusca vineyard, Lusk, Co. Dublin. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| IT | Italy | Italia | `wine` | 44,384 (2025) | 725,732 (2025) | yes | `official_loaded` |  |
| JP | Japan | 日本 | `wine` | 856 (2025) | 17,523 (2025) | yes | `official_partial` |  |
| JO | Jordan | الأردن | `wine` | — | 3,502 (2025) | yes | `none_exists` | OIV records no wine production. Grape wine is made today by named producers: Zumot (Saint George) and Haddad (Jordan River, Mount Nebo); vineyards at Mafraq and Madaba. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| KZ | Kazakhstan | Қазақстан / Казахстан | `wine` | 381 (2024) | 10,267 (2025) | yes | `pending` |  |
| KE | Kenya | Kenya | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Leleshwa (Rift Valley Winery), Naivasha. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| XK | Kosovo | Kosovë / Косово | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Stone Castle and others, Rahovec valley. Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; political note |
| KW | Kuwait | الكويت | `viticulture_only` | — | 23 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| KG | Kyrgyzstan | Кыргызстан | `wine` | 30 (2024) | 2,843 (2025) | yes | `pending` |  |
| LV | Latvia | Latvija | `wine` | 24 (2025) | — | yes | `none_exists` |  |
| LB | Lebanon | لبنان | `wine` | 25 (2024) | 6,816 (2025) | yes | `none_exists` |  |
| LY | Libya | ليبيا | `viticulture_only` | — | 8,542 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| LI | Liechtenstein | Liechtenstein | `wine` | — | — | yes | `official_partial` | OIV records no wine production. Grape wine is made today by named producers: Hofkellerei des Fürsten von Liechtenstein (Herawingert, Vaduz) and other growers. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| LT | Lithuania | Lietuva | `wine` | 40 (2025) | 2,000 (1999) | yes | `none_exists` |  |
| LU | Luxembourg | Lëtzebuerg / Luxembourg / Luxemburg | `wine` | 85 (2025) | 1,190 (2025) | yes | `official_loaded` |  |
| MG | Madagascar | Madagasikara / Madagascar | `wine` | 78 (2024) | 2,720 (2025) | yes | `pending` |  |
| MT | Malta | Malta | `wine` | 11 (2025) | 424 (2025) | yes | `official_loaded` |  |
| MU | Mauritius | Maurice / Mauritius | `wine` | 34 (2024) | — | no (added from OIV) | `pending` |  |
| MX | Mexico | Mexko / Meejikoo / México | `wine` | 423 (2025) | 39,514 (2025) | yes | `pending` |  |
| MD | Moldova | Republica Moldova | `wine` | 1,785 (2025) | 109,700 (2025) | yes | `official_loaded` | 7 wine names: DOP Romăneşti, Ciumai, Dealul Craveţ, Tigheci; IGP Codru, Valul lui Traian, Ştefan Vodă (Divin IGP is a brandy). Grapes from the single documents; locations approximate. |
| MN | Mongolia | Монгол Улс | `wine` | 3 (2024) | — | no (added from OIV) | `pending` |  |
| ME | Montenegro | Montenegro | `wine` | 101 (2024) | 2,561 (2025) | yes | `pending` |  |
| MA | Morocco | ⵍⵎⵖⵔⵉⴱ / المغرب | `wine` | 431 (2024) | 43,034 (2025) | yes | `pending` |  |
| MM | Myanmar | မြန်မာ | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Red Mountain Estate (Nyaungshwe) and Aythaya (Taunggyi), Shan State. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| NA | Namibia | Namibia | `wine` | — | 9,619 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Neuras (Hardap) and Kristall Kellerei (Omaruru). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| NL | Netherlands | Koninkrijk der Nederlanden | `wine` | 12 (2025) | 340 (2025) | yes | `official_loaded` |  |
| NZ | New Zealand | New Zealand / Aotearoa | `wine` | 3,740 (2025) | 42,520 (2025) | yes | `official_loaded` |  |
| MK | North Macedonia | Северна Македонија / Maqedonia e Veriut | `wine` | 867 (2024) | 23,149 (2025) | yes | `pending` |  |
| NO | Norway | Noreg / Norge | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Lerkekåsa (Gvarv, Telemark), Baldervoll (Sogndal). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| PK | Pakistan | Pakistan / پاکستان | `viticulture_only` | — | 16,340 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| PS | Palestine | دولة فلسطين | `wine` | — | 3,470 (2025) | yes | `none_exists` | OIV records no wine production. Grape wine is made today by named producers: Cremisan (Salesian monastery, Beit Jala near Bethlehem, since 1885) and Taybeh Winery (Taybeh, Ramallah). Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; political note |
| PA | Panama | Panamá | `wine` | 1 (2024) | — | no (added from OIV) | `pending` |  |
| PY | Paraguay | Paraguái / Paraguay | `wine` | 18 (2025) | 147 (2025) | yes | `pending` |  |
| PE | Peru | Perú / Piruw | `wine` | 778 (2025) | 42,871 (2025) | yes | `pending` |  |
| PH | Philippines | Philippines | `wine` | — | 306 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Gapuz Grapes Farm, Bauang, La Union (grape wine on sale). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| PL | Poland | Polska | `wine` | 5 (2024) | — | yes | `none_exists` |  |
| PT | Portugal | Portugal | `wine` | 5,956 (2025) | 171,349 (2025) | yes | `official_loaded` |  |
| QA | Qatar | قطر | `viticulture_only` | — | 1 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| CV | Republic of Cabo Verde | Cabo Verde / Kabu Verdi | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Chã das Caldeiras cooperative (Vinho do Fogo), Fogo island. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| KR | Republic of Korea | 대한민국 | `wine` | — | 15,908 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Yeongdong wine area (many small wineries). Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; National register or regulator; Wikipedia/Wikidata only as flagged secondary source when no official register exists. The only Korean GI in the UK 'wines' register (Gochang bokbunja-ju) is a black-raspberry wine, not grape wine, and is excluded. |
| RO | Romania | România | `wine` | 3,265 (2025) | 187,154 (2025) | yes | `official_loaded` |  |
| RU | Russian Federation | Россия | `wine` | 5,721 (2025) | 110,214 (2025) | yes | `pending` |  |
| RE | Réunion | La Réunion | `wine` | — | 41 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Chai de Cilaos cooperative, Cirque de Cilaos. Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; overseas, shown with FR |
| SM | San Marino | San Marino | `wine` | — | — | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Cantina San Marino (Consorzio Vini Tipici di San Marino). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| SA | Saudi Arabia | السعودية | `viticulture_only` | — | 4,986 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| RS | Serbia | Србија | `wine` | 508 (2025) | 18,201 (2025) | yes | `official_partial` |  |
| SK | Slovakia | Slovensko | `wine` | 318 (2025) | 13,003 (2025) | yes | `official_loaded` |  |
| SI | Slovenia | Slovenija | `wine` | 485 (2025) | 14,131 (2025) | yes | `official_loaded` |  |
| ZA | South Africa | South Africa / Suid-Afrika | `wine` | 10,204 (2025) | 108,820 (2025) | yes | `official_partial` | Full Wine of Origin hierarchy: Greater Cape, 7 geographical units, Cape Coast, 6 regions, 32 districts and 102 wards. Taken from the list as published by WOSA (a trade body, so labelled secondary): the official SAWIS site (sawis.co.za) is blocked from this environment. No official WO boundaries were reachable; units show a point at their namesake place (GeoNames) or the province outline, both approximate. |
| SE | Sweden | Sverige | `wine` | — | 150 (2025) | yes | `none_exists` | OIV records no wine production. Grape wine is made today by named producers: About 50-70 commercial vineyards, mostly in Skåne (e.g. Arilds Vingård). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| CH | Switzerland | Schweiz / Suisse / Svizzera / Svizra | `wine` | 820 (2025) | 15,570 (2025) | yes | `official_loaded` | 63 AOCs (cantonal, regional, local). 32 further names protected in the UK (Neuchâtel commune designations, traditional names such as Fendant or Dôle) are kept and labelled as not separate AOCs. Boundaries pending. |
| SY | Syria | سوريا | `wine` | 1 (2017) | 46,991 (2025) | yes | `none_exists` |  |
| TW | Taiwan | 中華民國 | `wine` | — | 2,362 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Weightstone Vineyard Estate (Puli, Nantou; growers in Changhua). Confirmed from news, tourism and producer pages (secondary sources); no official statistics.; political note |
| TJ | Tajikistan | Тоҷикистон | `wine` | 2 (2024) | 38,485 (2025) | yes | `pending` |  |
| TZ | Tanzania | Tanzania | `wine` | — | 2,829 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Dodoma Wine Company and others around Dodoma (Makutupora). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| TH | Thailand | ประเทศไทย | `wine` | 5 (2024) | 5,293 (2025) | yes | `pending` |  |
| TN | Tunisia | تونس | `wine` | 319 (2024) | 24,053 (2025) | yes | `pending` |  |
| TR | Turkey | Türkiye | `wine` | 648 (2024) | 395,000 (2025) | yes | `official_loaded` |  |
| TM | Turkmenistan | Türkmenistan | `wine` | 516 (2024) | 21,495 (2025) | yes | `pending` |  |
| UA | Ukraine | Україна | `wine` | 734 (2024) | 29,778 (2025) | yes | `pending` |  |
| AE | United Arab Emirates | الإمارات العربية المتحدة | `viticulture_only` | — | 15 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| GB | United Kingdom | United Kingdom | `wine` | 124 (2025) | 4,890 (2025) | yes | `official_partial` |  |
| UY | Uruguay | Uruguay | `wine` | 622 (2025) | 5,797 (2025) | yes | `pending` |  |
| UZ | Uzbekistan | Oʻzbekiston | `wine` | 188 (2024) | 125,000 (2025) | yes | `pending` |  |
| VE | Venezuela | Venezuela | `wine` | — | 1,358 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Bodegas Pomar, Carora (vineyards at Altagracia, Lara). Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| VN | Vietnam | Việt Nam | `wine` | — | 854 (2025) | yes | `pending` | OIV records no wine production. Grape wine is made today by named producers: Ladofoods (Vang Dalat, Chateau Dalat), Da Lat; vineyards in Ninh Thuan. Confirmed from news, tourism and producer pages (secondary sources); no official statistics. |
| YE | Yemen | اليمن | `viticulture_only` | — | 12,783 (2025) | no (added from OIV) | `none_exists` | OIV records vineyard surface area but no wine production (vineyards are mainly table/dried grapes). |
| ZW | Zimbabwe | Zimbabwe | `wine` | 14 (2025) | 467 (2025) | yes | `pending` |  |

## Excluded (project rule)

| ISO | Reason | OIV wine prod. (1000 hl) | OIV vineyard (ha) |
|---|---|---|---|
| US | Excluded by project rule (United States, incl. all states and territories) | 20,000 (2025) | 415,000 (2025) |
| ES | Excluded by project rule (Spain, incl. Canary Islands, Balearics, Ceuta, Melilla) | 28,679 (2025) | 918,594 (2025) |
| AU | Excluded by project rule (Australia, incl. all states, GI zones/regions/subregions and external territories) | 11,340 (2025) | 158,961 (2025) |
| IL | Excluded by project rule (Israel), added at the project owner's request on 2026-12-12 | 400 (2024) | 9,009 (2025) |

## OIV names not treated as countries

- **Belgium and Luxemburg**: Historical OIV aggregate; covered by BE and LU individually
- **Global**: World total, not a country
- **Netherlands Antilles**: Dissolved 2010; no wine or vineyard values recorded by OIV
- **Serbia And Montenegro**: State union dissolved 2006; covered by RS and ME individually

## OIV names with no positive wine or vineyard value (out of scope)

American Samoa, Andorra, Angola, Antigua and Barbuda, Aruba, Bahamas, Bangladesh, Barbados, Belize, Benin, Bermuda, Bhutan, Botswana, Brunei Darussalam, Burkina Faso, Burundi, Cabo Verde, Cambodia, Cameroon, Cayman Islands, Central African Republic, Chad, China, Hong Kong SAR, China, Macao SAR, Comoros, Congo, Congo (the Democratic Republic of the), Cook Islands, Costa Rica, Côte d'Ivoire, Djibouti, Dominica, Dominican Republic, El Salvador, Equatorial Guinea, Eritrea, Eswatini, Faroe Islands, Fiji, Finland, French Guiana, French Polynesia, Gabon, Gambia, Ghana, Greenland, Guadeloupe, Guam, Guinea, Guinea-Bissau, Guyana, Haiti, Indonesia, Ireland, Jamaica, Kenya, Kiribati, Korea (the Democratic People's Republic of), Lao People's Democratic Republic, Lesotho, Liberia, Liechtenstein, Malawi, Malaysia, Maldives, Mali, Marshall Islands, Martinique, Mauritania, Micronesia, Monaco, Montserrat, Mozambique, Myanmar, Nauru, Nepal, New Caledonia, Nicaragua, Niger, Nigeria, Niue, Norfolk Island, Norway, Oman, Palau, Papua New Guinea, Rwanda, Saint Helena, Saint Kitts and Nevis, Saint Lucia, Saint Pierre And Miquelon, Saint Vincent and the Grenadines, Samoa, San Marino, Sao Tome and Principe, Senegal, Seychelles, Sierra Leone, Singapore, Solomon Islands, Somalia, South Sudan, Sri Lanka, Sudan, Suriname, Timor-Leste, Togo, Tonga, Trinidad and Tobago, Tuvalu, Uganda, Vanuatu, Virgin Islands, Zambia.
