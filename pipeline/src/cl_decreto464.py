"""Chile: Zonificación vitícola (wine denominations of origin) of Decreto 464 de 1994, Ministerio de Agricultura, in the
consolidated version of LeyChile (Biblioteca del Congreso Nacional), "Última Versión 14-JUL-2026", idNorma 13601,
saved in pipeline/raw/cl_sag/decreto_464_consolidado_2026-07-14.txt (fetched with a headless browser: bcn.cl answers
plain HTTP clients with 401 from its CDN).

The hierarchy below is a transcription of Article 1 (Regiones, Subregiones, Zonas, Áreas; text of Decretos 56/2018 and
27/2025) and Article 3 bis (Denominación de origen especial "Secano Interior"). Each unit carries the legal limit as
written in the decree. The UK GI register lists the same names as protected in the UK in the EU-Chile labelling form
("Valle del Maipo whether or not followed by Pirque"); those rows are attached to the matching decree unit as a second
official source, and their spelling errors are recorded, not copied.

`cl_records(uk_rows, uk_meta)` is used by build_regions.py. Run this file directly to replace only the Chilean records.
"""
import json, pathlib, re
from unidecode import unidecode

ROOT = pathlib.Path(__file__).resolve().parents[2]
TXT = ROOT / "pipeline" / "raw" / "cl_sag" / "decreto_464_consolidado_2026-07-14.txt"
URL = "https://www.bcn.cl/leychile/navegar?idNorma=13601"
ACCESSED = "2026-12-11"
SRC = {"url": URL, "title": "Decreto 464 de 1994 (Ministerio de Agricultura): establece zonificación vitícola y fija normas para su "
                            "utilización. Texto consolidado, última versión 14-JUL-2026",
       "publisher": "Biblioteca del Congreso Nacional de Chile (LeyChile)", "accessed": ACCESSED, "tier": "official",
       "note": "Article 1 (regions, subregions, zones, areas) and Article 3 bis (Secano Interior)."}

R, S, Z, A, DOE = "Región vitícola", "Subregión", "Zona", "Área", "Denominación de origen especial"
C = "cuyo límite está definido por la comuna del mismo nombre"
# (name, level, parent name or None, legal limit / scope as written in the decree, decree that set the current text)
UNITS = [
    ("Atacama", R, None, "III Región Administrativa de Atacama", "D.464/1994"),
    ("Valle de Copiapó", S, "Atacama", "provincia de igual nombre", "D.464/1994"),
    ("Valle del Huasco", S, "Atacama", "provincia de igual nombre", "D.464/1994"),
    ("Coquimbo", R, None, "IV Región Administrativa de Coquimbo", "D.464/1994"),
    ("Valle del Elqui", S, "Coquimbo", "provincia de igual nombre", "D.464/1994"),
    ("La Serena", A, "Valle del Elqui", C, "D.464/1994"), ("Vicuña", A, "Valle del Elqui", C, "D.464/1994"),
    ("Paiguano", A, "Valle del Elqui", C, "D.464/1994"),
    ("Valle del Limarí", S, "Coquimbo", "provincia de igual nombre", "D.464/1994"),
    ("Ovalle", A, "Valle del Limarí", C, "D.464/1994"), ("Monte Patria", A, "Valle del Limarí", C, "D.464/1994"),
    ("Punitaqui", A, "Valle del Limarí", C, "D.464/1994"), ("Río Hurtado", A, "Valle del Limarí", C, "D.464/1994"),
    ("Valle del Choapa", S, "Coquimbo", "provincia de igual nombre", "D.464/1994"),
    ("Salamanca", A, "Valle del Choapa", C, "D.464/1994"), ("Illapel", A, "Valle del Choapa", C, "D.464/1994"),
    ("Aconcagua", R, None, "V Región Administrativa de Valparaíso", "D.56/2018"),
    ("Valle del Aconcagua", S, "Aconcagua", "provincias de San Felipe de Aconcagua, Los Andes y Quillota", "D.56/2018"),
    *[(n, A, "Valle del Aconcagua", C, "D.56/2018") for n in
      ["Panquehue", "Quillota", "Hijuelas", "Catemu", "Llaillay", "San Felipe", "Santa María", "Calle Larga", "San Esteban"]],
    ("Valle de Casablanca", S, "Aconcagua", "comuna del mismo nombre", "D.56/2018"),
    ("Valle de San Antonio", S, "Aconcagua", "provincia de igual nombre", "D.56/2018"),
    ("Valle de Leyda", Z, "Valle de San Antonio", "comunas de San Antonio y Santo Domingo", "D.56/2018"),
    ("San Juan", A, "Valle de Leyda", "comuna de San Antonio", "D.56/2018"),
    ("Santo Domingo", A, "Valle de Leyda", C, "D.56/2018"),
    ("Lo Abarca", A, "Valle de San Antonio", "localidad rural del mismo nombre en la comuna de Cartagena", "D.56/2018"),
    ("Cartagena", A, "Valle de San Antonio", C, "D.56/2018"), ("Algarrobo", A, "Valle de San Antonio", C, "D.56/2018"),
    ("Valle del Marga-Marga", A, "Aconcagua", "comuna de Quilpué", "D.56/2018"),
    ("Zapallar", A, "Aconcagua", C, "D.56/2018"),
    ("Valle Central", R, None, "desde la provincia de Chacabuco (Región Metropolitana) hasta las provincias de Cauquenes y "
                               "Linares (VII Región del Maule)", "D.56/2018"),
    ("Valle del Maipo", S, "Valle Central", "todas las provincias de la Región Metropolitana de Santiago", "D.56/2018"),
    ("Santiago", A, "Valle del Maipo", "comunas de Peñalolén y La Florida", "D.56/2018"),
    ("Pirque", A, "Valle del Maipo", C, "D.56/2018"),
    ("Puente Alto", A, "Valle del Maipo", "comuna del mismo nombre y la comuna de La Pintana", "D.56/2018"),
    ("Buin", A, "Valle del Maipo", "comuna del mismo nombre y las comunas de Paine y San Bernardo", "D.56/2018"),
    ("Isla de Maipo", A, "Valle del Maipo", C, "D.56/2018"),
    ("Talagante", A, "Valle del Maipo", "comuna del mismo nombre y las comunas de Peñaflor, El Monte y Padre Hurtado", "D.56/2018"),
    ("Melipilla", A, "Valle del Maipo", "comuna del mismo nombre y la comuna de San Pedro", "D.56/2018"),
    *[(n, A, "Valle del Maipo", C, "D.56/2018") for n in ["Alhué", "María Pinto", "Colina", "Calera de Tango", "Til Til", "Lampa"]],
    ("Valle del Rapel", S, "Valle Central", "provincias de Cachapoal, Colchagua y Cardenal Caro (VI Región)", "D.56/2018"),
    ("Valle del Cachapoal", Z, "Valle del Rapel", "provincia de igual nombre", "D.56/2018"),
    ("Rancagua", A, "Valle del Cachapoal", "comuna del mismo nombre y las comunas de Graneros, Mostazal, Codegua y Olivar", "D.56/2018"),
    ("Requínoa", A, "Valle del Cachapoal", C, "D.56/2018"),
    ("Rengo", A, "Valle del Cachapoal", "comuna del mismo nombre y las comunas de Malloa y Quinta de Tilcoco", "D.56/2018"),
    ("Peumo", A, "Valle del Cachapoal", "comuna del mismo nombre y las comunas de Pichidegua, Las Cabras y San Vicente", "D.56/2018"),
    ("Machalí", A, "Valle del Cachapoal", C, "D.56/2018"), ("Coltauco", A, "Valle del Cachapoal", C, "D.56/2018"),
    ("Valle de Colchagua", Z, "Valle del Rapel", "provincias de Colchagua y Cardenal Caro", "D.56/2018"),
    ("San Fernando", A, "Valle de Colchagua", C, "D.56/2018"), ("Chimbarongo", A, "Valle de Colchagua", C, "D.56/2018"),
    ("Nancagua", A, "Valle de Colchagua", "comuna del mismo nombre y la comuna de Placilla", "D.56/2018"),
    ("Santa Cruz", A, "Valle de Colchagua", "comuna del mismo nombre y la comuna de Chépica", "D.56/2018"),
    *[(n, A, "Valle de Colchagua", C, "D.56/2018") for n in
      ["Palmilla", "Peralillo", "Lolol", "Marchigüe", "Litueche", "La Estrella", "Paredones", "Pumanque"]],
    ("Los Lingues", A, "Valle de Colchagua", "localidad rural del mismo nombre en la comuna de San Fernando", "D.56/2018"),
    ("Apalta", A, "Valle de Colchagua", "localidad rural del mismo nombre en la comuna de Santa Cruz", "D.56/2018"),
    ("Valle de Curicó", S, "Valle Central", "provincia de Curicó y la comuna de Río Claro (provincia de Talca)", "D.56/2018"),
    ("Valle del Teno", Z, "Valle de Curicó", "comunas de Teno, Romeral, Rauco, Hualañé y Vichuquén", "D.56/2018"),
    ("Rauco", A, "Valle del Teno", "comuna del mismo nombre y la comuna de Hualañé", "D.56/2018"),
    ("Romeral", A, "Valle del Teno", "comuna del mismo nombre y la comuna de Teno", "D.56/2018"),
    ("Vichuquén", A, "Valle del Teno", C, "D.56/2018"), ("Licantén", A, "Valle del Teno", C, "D.56/2018"),
    ("Valle del Lontué", Z, "Valle de Curicó", "comunas de Curicó, Molina y Sagrada Familia y la comuna de Río Claro", "D.56/2018"),
    ("Molina", A, "Valle del Lontué", "comuna del mismo nombre y las comunas de Río Claro y Curicó", "D.56/2018"),
    ("Sagrada Familia", A, "Valle del Lontué", C, "D.56/2018"),
    ("Valle del Maule", S, "Valle Central", "provincia de Talca (salvo Río Claro), provincia de Linares y comuna de Cauquenes",
     "D.56/2018"),
    ("Valle del Claro", Z, "Valle del Maule", "comunas de Talca, San Clemente, Pencahue, Maule, Pelarco, San Rafael, Empedrado y "
                                              "Curepto", "D.56/2018"),
    ("Talca", A, "Valle del Claro", "comuna del mismo nombre y las comunas de Maule y Pelarco", "D.56/2018"),
    *[(n, A, "Valle del Claro", C, "D.56/2018") for n in ["Pencahue", "San Clemente", "San Rafael", "Empedrado", "Curepto"]],
    ("Valle del Loncomilla", Z, "Valle del Maule", "comunas de San Javier, Villa Alegre, Retiro, Parral, Linares, Yerbas Buenas, "
                                                   "Colbún y Longaví", "D.56/2018"),
    ("Linares", A, "Valle del Loncomilla", "comuna del mismo nombre y la comuna de Yerbas Buenas", "D.56/2018"),
    *[(n, A, "Valle del Loncomilla", C, "D.56/2018") for n in
      ["San Javier", "Villa Alegre", "Parral", "Colbún", "Longaví", "Retiro"]],
    ("Valle del Tutuvén", Z, "Valle del Maule", "comuna de Cauquenes", "D.56/2018"),
    ("Cauquenes", A, "Valle del Tutuvén", C, "D.56/2018"),
    ("Sur", R, None, "desde las provincias del Valle del Itata, Punilla y Diguillín (Región de Ñuble) hasta la provincia de "
                     "Malleco (IX Región de La Araucanía)", "D.56/2018"),
    ("Valle del Itata", S, "Sur", "comunas de Chillán, Coelemu, Ránquil, Quillón, Portezuelo, Ninhue, Treguaco, Quirihue, San "
                                  "Nicolás, Bulnes y San Carlos (Ñuble) y la comuna de Florida (Concepción)", "D.56/2018"),
    ("Chillán", A, "Valle del Itata", "comuna del mismo nombre y las comunas de Bulnes, San Carlos, Chillán Viejo y Ñiquén", "D.56/2018"),
    ("Quillón", A, "Valle del Itata", "comuna del mismo nombre y las comunas de Ránquil y Florida", "D.56/2018"),
    ("Portezuelo", A, "Valle del Itata", "comuna del mismo nombre y las comunas de Ninhue, Quirihue y San Nicolás", "D.56/2018"),
    ("Coelemu", A, "Valle del Itata", "comuna del mismo nombre y la comuna de Treguaco", "D.56/2018"),
    ("Valle del Biobío", S, "Sur", "comunas de Yumbel, Nacimiento, Mulchén, Negrete y Laja (provincia de Biobío)", "D.56/2018"),
    ("Yumbel", A, "Valle del Biobío", "comuna del mismo nombre y la comuna de Laja", "D.56/2018"),
    ("Mulchén", A, "Valle del Biobío", "comuna del mismo nombre y las comunas de Nacimiento y Negrete", "D.56/2018"),
    ("Valle del Malleco", S, "Sur", "comunas de Angol, Collipulli, Ercilla, Los Sauces, Lumaco, Purén, Renaico, Traiguén y "
                                    "Victoria (provincia de Malleco)", "D.56/2018"),
    ("Traiguén", A, "Valle del Malleco", C, "D.56/2018"),
    ("Austral", R, None, "desde la provincia de Cautín (La Araucanía) hasta donde las condiciones edafoclimáticas permitan el "
                         "desarrollo de la vid", "D.27/2025"),
    ("Valle del Cautín", S, "Austral", "comunas de Perquenco y Galvarino (provincia de Cautín)", "D.27/2025"),
    ("Valle de Osorno", S, "Austral", "comunas de Osorno, San Pablo y Purranque (provincia de Osorno) y La Unión y Futrono "
                                      "(provincia del Ranco)", "D.27/2025"),
    ("Chiloé", S, "Austral", "totalidad del archipiélago de la provincia del mismo nombre", "D.27/2025"),
    ("Rapa Nui - Isla de Pascua", A, None, "totalidad del territorio insular de la comuna del mismo nombre", "D.27/2025"),
    ("Secano Interior", DOE, None, "áreas de secano de Rauco, Romeral, Molina, Sagrada Familia, Talca, Pencahue, San Clemente, San "
     "Rafael, San Javier, Villa Alegre, Parral, Linares, Cauquenes, Chillán, Quillón, Portezuelo, Coelemu o Yumbel; only for wines "
     "of País or Cinsault (Art. 3 bis)", "D.7/2015"),
]
DISPLAY = {R: lambda n: f"Región Vitícola {'del ' if n in ('Valle Central', 'Sur') else 'de ' if n != 'Austral' else ''}{n}"}
# UK register spellings that differ from the decree (the decree wins; the UK form is kept as a note)
UK_FIX = {"puemo": "peumo", "san clamente": "san clemente", "maria pinto": "maria pinto", "valle del bio bio": "valle del biobio",
          "valle del curico": "valle de curico", "valle de cachapoal": "valle del cachapoal", "valle de choapa": "valle del choapa",
          "valle de aconcagua": "valle del aconcagua", "valle de valle de san antonio": "valle de san antonio"}



def year_created(by):
    """Audit E7 CHECK: an amending decree's year is not the year a unit was created. Only units whose text is still
    the 1994 original get 1994; for the rest the consolidated text does not show when the name first appeared."""
    if by == "D.464/1994":
        return {"value": 1994, "unit": "year", "sources": [SRC], "note": "Named in the original text of Decreto 464 of 1994."}
    return {"value": None,  # schema: an unknown carries only value and note
            "note": f"The current text for this unit was set by {by.replace('D.', 'Decreto ').replace('/', ' of ')}. The consolidated "
                    "text does not show whether the name was already in the 1994 decree, so the year it was first named is not "
                    "sourced yet. The zoning system itself dates from Decreto 464 of 1994."}

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unidecode(s).lower()).strip("-")


def norm(s):
    s = re.sub(r"[^a-z0-9]+", " ", unidecode(s).lower()).strip()
    return UK_FIX.get(s, s)


def cl_records(uk_rows=(), uk_meta=None):
    names = [u[0] for u in UNITS]
    dup = {n for n in names if names.count(n) > 1}
    assert not dup, dup
    ids, recs = {}, []
    for name, level, parent, limit, by in UNITS:
        i = f"cl-{slug(name)}"
        if level == R:
            i = f"cl-region-{slug(name)}"
        ids[name] = i
    for name, level, parent, limit, by in UNITS:
        disp = DISPLAY[level](name) if level in DISPLAY else name
        rec = {"id": ids[name], "name": {"local": disp, **({"alt": [name]} if disp != name else {})}, "country": "CL",
               "parent": ids[parent] if parent else None, "children": [ids[n] for n, _, p, _, _ in UNITS if p == name],
               "classification": {"scheme": "Chile: Decreto 464 de 1994 (zonificación vitícola / denominación de origen)",
                                  "level": level, "eu_type": None, "register_id": f"D.464/1994 Art. {'3 bis' if level == DOE else '1'}",
                                  "status": "registered",
                                  "year_created": year_created(by),
                                  "governing_body": "Ministerio de Agricultura; Servicio Agrícola y Ganadero (SAG) controls use",
                                  "status_note": f"Legal limit: {limit}."},
               "identity_sources": [SRC],
               "completeness": {"phase": "index", "expert_reviewed": False,
                                "missing": ["boundary (from the comunas/provinces named in the legal limit)", "all content groups"]}}
        recs.append(rec)
    by_key = {}
    for r in recs:
        for n in [r["name"]["local"], *r["name"].get("alt", [])]:
            by_key.setdefault(norm(n), []).append(r)
    unmatched = []
    for row in uk_rows:
        title = re.sub(r"\s+", " ", row["title"]).strip()
        parts = [norm(p) for p in title.split(" whether or not followed by ")]
        cands = by_key.get(parts[-1], [])
        if len(cands) > 1 and len(parts) > 1:  # same name at two levels: prefer the one under the named parent chain
            cands = [c for c in cands if c["parent"] and norm(next(x for x in recs if x["id"] == c["parent"])["name"]["local"]) in parts[:-1]] or cands
        if len(cands) != 1:
            unmatched.append(title)
            continue
        r = cands[0]
        src = {"url": "https://www.gov.uk" + row["link"], "title": f"UK GI register: {title}",
               "publisher": "DEFRA, UK geographical indications register (GOV.UK)", "accessed": (uk_meta or {}).get("accessed", ACCESSED),
               "tier": "official", "note": "Protected in the UK under the UK-Chile agreement; listed in the EU-Chile labelling form."}
        r["identity_sources"].append(src)
        note = f" Also protected in the UK as \"{title}\""
        p_chain = []
        q = r
        while q["parent"]:
            q = next(x for x in recs if x["id"] == q["parent"])
            p_chain.append(norm(q["name"]["local"]))
            p_chain += [norm(a) for a in q["name"].get("alt", [])]
        if len(parts) > 1 and not all(p in p_chain for p in parts[:-1]):
            note += " (the UK listing places it under a different unit than the decree; the decree is followed)"
        if re.search(r"Puemo|Clamente", title):  # misspellings of Peumo and San Clemente in the UK listing
            note += " (UK spelling differs from the decree)"
        r["classification"]["status_note"] += note + "."
    return recs, unmatched


def write():
    uk = json.loads((ROOT / "pipeline" / "raw" / "uk_gi_wines.json").read_text())
    rows = [r for r in uk["rows"] if (r.get("country_of_origin") or [None])[0] == "chile"]
    recs, unmatched = cl_records(rows, uk)
    out = ROOT / "data" / "regions"
    for f in out.glob("cl-*.json"):
        f.unlink()
    for r in recs:
        (out / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
    idx = [i for i in json.loads((out / "index.json").read_text()) if i["country"] != "CL"]
    idx += [{"id": r["id"], "name": r["name"]["local"], "alt": r["name"].get("alt"), "translit": None, "country": "CL",
             "type": r["classification"]["level"], "status": "registered", "register_id": r["classification"]["register_id"]}
            for r in recs]
    (out / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=0))
    print("CL records:", len(recs), "| UK rows:", len(rows), "| UK rows not matched:", unmatched)


if __name__ == "__main__":
    write()
