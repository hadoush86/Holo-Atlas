"""Argentina: locations for the INV I.G./D.O.C. records, from the Instituto Geográfico Nacional (IGN) WFS
(https://wms.ign.gob.ar/geoserver/ows): ign:departamento (departments / partidos, with INDEC codes) and the BAHRA gazetteer
(ign:localidad_bahra, ign:sublocalidad_entidad_bahra: official settlement points). Saved, not committed, in pipeline/raw/ar_ign/.

The INV list gives each I.G.'s location (province, or department and province) but not its legal limit; the limit is in each
INV resolution, which is not transcribed here. So:
 - I.G. named after its province or after a department of its province: that IGN polygon, flagged approx (the resolution
   may define a smaller area, e.g. only the irrigated oases).
 - Valle de Uco and Cuyo: the INV list itself says what they are made of (departments San Carlos, Tunuyán, Tupungato;
   provinces Mendoza, San Juan, San Luis); drawn as that union, not flagged approx.
 - Districts / localities inside a department (Agrelo, Vistalba, La Consulta ...): point from the BAHRA gazetteer when the
   name is found in that department; otherwise the department frames it. No outline in either case, flagged approx.
 - Multi-province zones whose extent the list does not state (Patagonia, Valles Calchaquíes, Valles del Famatina, ...):
   no location; the page frames the country.
Province polygons are the union of their IGN departments (INDEC code prefix).
"""
import json, pathlib, re, time, sys

from shapely.geometry import shape, Point
from shapely.ops import unary_union
from unidecode import unidecode

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_boundaries import write_geojson, location_block  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw" / "ar_ign"
DATA = ROOT / "data"
TODAY = time.strftime("%Y-%m-%d")
IGN = {"url": "https://wms.ign.gob.ar/geoserver/ows", "title": "IGN WFS: ign:departamento, ign:localidad_bahra, "
       "ign:sublocalidad_entidad_bahra", "publisher": "Instituto Geográfico Nacional de la República Argentina (IGN); BAHRA",
       "accessed": TODAY, "tier": "official"}
PROV = {"Buenos Aires": "06", "Catamarca": "10", "Córdoba": "14", "Chubut": "26", "Entre Ríos": "30", "Jujuy": "38", "La Rioja": "46",
        "Mendoza": "50", "Neuquén": "58", "Río Negro": "62", "Salta": "66", "San Juan": "70", "San Luis": "74", "Tucumán": "90"}
EXPLICIT = {"ar-valle-de-uco": ("depts", "Mendoza", ["San Carlos", "Tunuyán", "Tupungato"]),
            "ar-cuyo": ("provs", None, ["Mendoza", "San Juan", "San Luis"])}
ALIAS = {"russel": "russell"}  # INV spelling / BAHRA spelling
# INV name -> IGN department name, where the I.G. carries the department's short name
DEPT_ALIAS = {("46", "felipe varela"): "general felipe varela", ("62", "general conesa"): "conesa",
              ("62", "pichimahuida"): "pichi mahuida"}


def k(s):
    s = re.sub(r"\s+argentina$", "", (s or "").strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", unidecode(s).lower()).strip()


def load():
    depts = {}
    for f in json.loads((RAW / "departamento.json").read_text())["features"]:
        p = f["properties"]
        g = shape(f["geometry"])
        depts[(p["in1"][:2], k(p["nam"]))] = g if g.is_valid else g.buffer(0)
    pts = {}
    for fn in ("localidad_bahra.json", "entidad_bahra.json"):
        for f in json.loads((RAW / fn).read_text())["features"]:
            p = f["properties"]
            pts.setdefault((p["cod_pcia"], k(p["nom_depto"]), k(p["fna"])), Point(float(p["long_gd"]), float(p["lat_gd"])))
    return depts, pts


def province(depts, code):
    return unary_union([g for (c, _), g in depts.items() if c == code])


def main():
    from ar_inv import ar_records
    depts, pts = load()
    done = {"polygon": 0, "point": 0, "dept_frame": 0, "none": 0}
    for r in ar_records():
        rid, name = r["id"], r["name"]["local"]
        loc_txt = re.search(r"Location per INV: (.*?)\. Norm", r["classification"]["status_note"]).group(1)
        f = DATA / "regions" / f"{rid}.json"
        rec = json.loads(f.read_text())
        geom, approx, note, point, frame = None, True, None, None, None
        if rid == "ar-distrito-medrano":  # INV: "located in the departments of Rivadavia and Junín, Mendoza"
            frame = unary_union([depts[("50", "rivadavia")], depts[("50", "junin")]])
            note = ("The INV list places it in the departments of Rivadavia and Junín (Mendoza); framed by those two departments, "
                    "no outline: the INV resolution's legal limit was not transcribed.")
        elif rid in EXPLICIT:
            kind, pv, ns = EXPLICIT[rid]
            geom = (unary_union([depts[(PROV[pv], k(n))] for n in ns]) if kind == "depts"
                    else unary_union([province(depts, PROV[n]) for n in ns]))
            approx = False
            note = f"Union of the IGN {'departments' if kind == 'depts' else 'provinces'} that the INV list names as forming this I.G.: {', '.join(ns)}."
        elif "," not in loc_txt and loc_txt in PROV:
            code = PROV[loc_txt]
            if k(name) == k(loc_txt):
                geom = province(depts, code)
                note = f"Drawn as the whole province of {loc_txt} (IGN); the INV resolution's legal limit was not transcribed."
            elif (code, DEPT_ALIAS.get((code, k(name)), k(name))) in depts:
                geom = depts[(code, DEPT_ALIAS.get((code, k(name)), k(name)))]
                note = (f"Drawn as the IGN department of {name} ({loc_txt}), whose name the I.G. carries; the INV resolution's legal "
                        "limit was not transcribed and may be smaller.")
            else:  # a locality named only with its province: use the gazetteer if the name is unique in that province
                hits = [(dp, pt) for (c, dp, n), pt in pts.items() if c == code and n == k(name)]
                if len(hits) == 1:
                    point, frame = hits[0][1], depts.get((code, hits[0][0]))
                    note = (f"Locality in the department of {hits[0][0].title()} ({loc_txt}); point from the IGN/BAHRA gazetteer, "
                            "no outline: the INV resolution's legal limit was not transcribed.")
        elif "," in loc_txt:
            dept, pv = [x.strip() for x in loc_txt.rsplit(",", 1)]
            code = PROV.get(pv)
            if code and k(name).replace(f" {k(pv)}", "") == k(dept) and (code, k(dept)) in depts:  # "Victoria, Entre Ríos"
                geom = depts[(code, k(dept))]
                note = f"Drawn as the IGN department of {dept} ({pv}); the INV resolution's legal limit was not transcribed."
            elif code:
                nk = ALIAS.get(k(name), k(name))
                point = pts.get((code, k(dept), nk))
                frame = depts.get((code, k(dept)))
                note = (f"Locality inside the department of {dept} ({pv}). "
                        + ("Point from the IGN/BAHRA gazetteer; " if point else "Not found in the IGN/BAHRA gazetteer, so the department frames it; ")
                        + "no outline: the INV resolution's legal limit was not transcribed.")
        if geom is not None:
            rel = f"boundaries/ar/{rid}.geojson"
            g = write_geojson(DATA / rel, geom, {"id": rid, "register_id": r["classification"]["register_id"], "source": "IGN"})
            rec["location"] = location_block(g, rel, "approx" if approx else "official", "approx" if approx else "municipality", IGN, note)
            done["polygon"] += 1
        elif frame is not None:
            p = point or frame.representative_point()
            b = frame.bounds
            rec["location"] = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                               "centroid": [round(p.x, 5), round(p.y, 5)], "bbox": [round(x, 5) for x in b], "sources": [IGN],
                               "boundary_note": note}
            done["point" if point else "dept_frame"] += 1
        else:
            rec.pop("location", None)
            done["none"] += 1
            print("no location:", rid, "|", loc_txt[:80])
        f.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print("AR:", done)


if __name__ == "__main__":
    main()
