"""Chile: boundaries for the Decreto 464 units, built from the legal limit written in the decree and the official
political-administrative division of the Biblioteca del Congreso Nacional (BCN, Mapas vectoriales: comunas, provincias,
regiones; https://www.bcn.cl/siit/mapas_vectoriales/index_html), saved (not committed) in pipeline/raw/cl_bcn/.

The decree defines most units as a comuna, a list of comunas, a province or a list of provinces, so the union of those
official polygons IS the legal limit (tier "official", resolution "comuna"/"province"). Exceptions, all flagged:
 - Áreas that are a rural locality inside a comuna (Lo Abarca, Los Lingues, Apalta): no official polygon exists for the
   locality, so no boundary is drawn; the record points to the comuna that contains it ("approx": true, point only).
 - Secano Interior: the decree covers only the dry-farmed (secano) parts of the listed comunas; the outline is the union of
   those comunas and is therefore larger than the legal area ("approx": true).
 - Región Austral: "from the province of Cautín to where soil and climate allow the vine"; drawn as Cautín plus every
   administrative region to the south, flagged approx.
 - Aconcagua (V Región de Valparaíso): the insular provinces (Isla de Pascua, and the comuna of Juan Fernández) are left out
   of the outline, because D.27/2025 makes Rapa Nui a separate area; noted on the record.
Run after build_regions/cl_decreto464 (it only adds `location` to cl-* records and writes data/boundaries/cl/).
"""
import json, pathlib, re, time

import fiona
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from unidecode import unidecode

import sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_boundaries import write_geojson, location_block  # noqa: E402
from cl_decreto464 import UNITS, R, DOE, cl_records  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "pipeline" / "raw" / "cl_bcn"
DATA = ROOT / "data"
TODAY = time.strftime("%Y-%m-%d")
BCN = {"url": "https://www.bcn.cl/siit/mapas_vectoriales/index_html",
       "title": "Mapas vectoriales: División comunal, provincial y regional de Chile (shapefiles)",
       "publisher": "Biblioteca del Congreso Nacional de Chile (BCN), Sistema Integrado de Información Territorial",
       "accessed": TODAY, "tier": "official",
       "note": "Union of the comunas/provinces named in the unit's legal limit in Decreto 464."}


def k(s):
    s = unidecode(s).lower().replace("'", "")
    s = re.sub(r"\b(region|del|de|la|los|las|el|libertador general bernardo o?higgins|libertador bernardo o?higgins)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def load():
    tf = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True).transform
    com, prov, reg, com_prov, prov_reg = {}, {}, {}, {}, {}
    with fiona.open(RAW / "comunas_final" / "comunas.shp") as c:
        for f in c:
            p = f["properties"]
            g = transform(tf, shape(f["geometry"]))
            com[k(p["Comuna"])] = g if g.is_valid else g.buffer(0)
            com_prov[k(p["Comuna"])] = k(p["Provincia"])
    with fiona.open(RAW / "Provincias_Final" / "Provincias.shp") as c:
        for f in c:
            p = f["properties"]
            g = transform(tf, shape(f["geometry"]))
            prov[k(p["Provincia"])] = g if g.is_valid else g.buffer(0)
            prov_reg[k(p["Provincia"])] = p["codregion"]
    with fiona.open(RAW / "Regiones" / "Regional.shp") as c:
        for f in c:
            p = f["properties"]
            g = transform(tf, shape(f["geometry"]))
            reg[p["codregion"]] = g if g.is_valid else g.buffer(0)
    return com, prov, reg, com_prov, prov_reg


def names(text):
    """'A, B y C' -> [A, B, C] (drops parenthetical notes)."""
    text = re.sub(r"\([^)]*\)", "", text)
    return [x.strip() for x in re.split(r",|\by\b", text) if x.strip()]


STRIP = re.compile(r"^(valle (del|de)|valle) ", re.I)
# comuna names spelled differently in the decree and in BCN's layer
ALIAS = {"paiguano": "paihuano", "til til": "tiltil"}  # the decree writes Paiguano; the comuna is officially Paihuano
PALIAS = {"san felipe aconcagua": "san felipe"}  # province named San Felipe de Aconcagua; layer name San Felipe


def spec(name, level, limit):
    """-> (kind, [names], approx, note) from the legal limit text."""
    n = STRIP.sub("", name)
    if level == R:
        return {"Atacama": ("reg", [3], False, None), "Coquimbo": ("reg", [4], False, None),
                "Aconcagua": ("reg-mainland", [5], False, "The insular territories of the V Región (Isla de Pascua, Juan Fernández) are "
                              "left out of the outline: D.27/2025 makes Rapa Nui a separate area."),
                "Valle Central": ("reg", [13, 6, 7], False, "Región Metropolitana, VI Región de O'Higgins and VII Región del Maule "
                                  "(the decree: from the province of Chacabuco to the provinces of Cauquenes and Linares)."),
                "Sur": ("sur", [], False, "Región de Ñuble, Región del Biobío and the province of Malleco."),
                "Austral": ("austral", [], True, "The decree's southern limit is 'where soil and climate allow the vine'; drawn as the "
                            "province of Cautín and every administrative region to the south.")}[name]
    if "localidad rural" in limit:
        return ("locality", [re.search(r"comuna de (.+)$", limit).group(1)], True,
                "Rural locality inside the comuna named; no official polygon for the locality, so no outline is drawn.")
    if level == DOE:
        return ("com", names(re.match(r"áreas de secano de (.+?);", limit).group(1).replace(" o ", " y ")), True,
                "Only the dry-farmed (secano) parts of these comunas qualify; the outline is the union of the comunas and is larger "
                "than the legal area.")
    if "cuyo límite está definido por la comuna del mismo nombre" in limit or limit == "comuna del mismo nombre":
        return ("com", [n], False, None)
    if limit.startswith("totalidad del territorio insular de la comuna"):
        return ("com", ["Isla de Pascua"], False, None)
    if limit.startswith("totalidad del archipiélago de la provincia"):
        return ("prov", [n], False, None)
    m = re.match(r"comuna del mismo nombre y (?:la|las) comunas? de (.+)$", limit)
    if m:
        return ("com", [n] + names(m.group(1)), False, None)
    if limit == "provincia de igual nombre":
        return ("prov", [n], False, None)
    if limit == "todas las provincias de la Región Metropolitana de Santiago":
        return ("reg", [13], False, None)
    if name == "Valle de Curicó":
        return ("prov+com", [["Curicó"], ["Río Claro"]], False, None)
    if name == "Valle del Maule":
        return ("maule", [], False, "Province of Talca without the comuna of Río Claro, province of Linares and the comuna of Cauquenes.")
    m = re.match(r"provincias de (.+)$", limit)
    if m:
        return ("prov", names(m.group(1)), False, None)
    m = re.match(r"comunas? de (.+)$", limit)
    if m:
        return ("com", names(m.group(1).replace(" y la comuna de ", ", ")), False, None)
    raise ValueError(f"no rule for {name}: {limit}")


def main():
    com, prov, reg, com_prov, prov_reg = load()

    def C(x):
        key = ALIAS.get(k(x), k(x))
        if key not in com:
            raise KeyError(f"comuna not in BCN layer: {x} ({key})")
        return com[key]

    def P(x):
        return prov[PALIAS.get(k(x), k(x))]

    recs = {r["name"].get("alt", [r["name"]["local"]])[0] if r["id"].startswith("cl-region-") else r["name"]["local"]: r
            for r in cl_records()[0]}
    done, points, out = 0, 0, DATA / "boundaries" / "cl"
    for name, level, parent, limit, by in UNITS:
        rid = recs[name]["id"]
        kind, ns, approx, note = spec(name, level, limit)
        if kind == "com":
            g, res = unary_union([C(x) for x in ns]), "comuna"
        elif kind == "prov":
            g, res = unary_union([P(x) for x in ns]), "province"
        elif kind == "reg":
            g, res = unary_union([reg[x] for x in ns]), "region"
        elif kind == "reg-mainland":
            g = reg[5].difference(unary_union([P("Isla de Pascua"), C("Juan Fernández")]).buffer(0.01))
            res = "region"
        elif kind == "sur":
            g = unary_union([reg[c] for c in (16, 8)] + [P("Malleco")]); res = "region/province"
        elif kind == "austral":
            g = unary_union([P("Cautín")] + [reg[c] for c in (14, 10, 11, 12)]); res = "region/province"
        elif kind == "prov+com":
            g, res = unary_union([P(x) for x in ns[0]] + [C(x) for x in ns[1]]), "province/comuna"
        elif kind == "maule":
            g = unary_union([P("Talca").difference(C("Río Claro").buffer(0.001)), P("Linares"), C("Cauquenes")]); res = "province/comuna"
        elif kind == "locality":
            cg = C(ns[0])
            c, b = cg.representative_point(), cg.bounds
            loc = {"boundary_file": None, "boundary_source_tier": "approx", "approx": True, "resolution": "approx",
                   "centroid": [round(c.x, 5), round(c.y, 5)], "bbox": [round(x, 5) for x in b], "sources": [BCN],
                   "boundary_note": f"{note} Point and frame are those of the comuna of {ns[0]}."}
            write_loc(rid, loc)
            points += 1
            continue
        rel = f"boundaries/cl/{rid}.geojson"
        g = write_geojson(DATA / rel, g, {"id": rid, "register_id": recs[name]["classification"]["register_id"],
                                          "source": "BCN División político-administrativa; Decreto 464 legal limit"})
        tier = "approx" if approx else "official"
        base = f"Union of the official BCN {res} polygons named in the decree's legal limit."
        loc = location_block(g, rel, tier, "municipality", BCN, base + (" " + note if note else ""))
        write_loc(rid, loc)
        done += 1
    print(f"CL: {done} boundaries written to {out.relative_to(ROOT)}, {points} locality points (no outline)")


LEGAL_NOTE = {
    "cl-chillan": "The decree adds the comunas of Chillán Viejo and Ñiquén to this area, but neither is in the comuna list of its "
                  "parent Valle del Itata, so about a third of this outline lies outside the parent. Drawn as the decree says.",
    "cl-licanten": "The decree lists Licantén as an area of the Valle del Teno zone, but the comuna of Licantén is not in Teno's comuna "
                   "list, so this outline lies outside its parent. Drawn as the decree says.",
}


def write_loc(rid, loc):
    if rid in LEGAL_NOTE:
        loc["boundary_note"] = (loc.get("boundary_note", "") + " " + LEGAL_NOTE[rid]).strip()
    f = DATA / "regions" / f"{rid}.json"
    r = json.loads(f.read_text())
    r["location"] = loc
    miss = [m for m in r["completeness"].get("missing", []) if not m.startswith("boundary")]
    if loc["boundary_file"] is None:
        miss = ["boundary (rural locality: no official polygon)"] + miss
    r["completeness"]["missing"] = miss
    f.write_text(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
