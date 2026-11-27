"""City of Copenhagen Official GIS WFS (wfs-kbhkort.kk.dk) + Frederiksberg & Greater CPH boundaries.

Fetches live official GeoJSON layers from Københavns Kommune:
  - k101:bydel                    (10 official Copenhagen City Districts)
  - k101:kvarter                  (67 official Copenhagen Neighbourhoods / kvarterer)
  - k101:bydele_m_traekronedaekke (2024 orthophoto tree canopy % per district)
  - k101:station_oversigtskort    (Metro & S-tog stations)
  - k101:badesteder               (Copenhagen harbour bathing zones)
  - k101:dp_soeer_vandloeb_f      (The Lakes / Søerne, Kastellet, Utterslev Mose)
  - k101:soe_frberg               (Frederiksberg Have canals & lakes)
  - k101:cykelsti_ruter           (Copenhagen cycle superhighways & green bike routes)
  - k101:sok_his_*                (Sub-district roder socioeconomic indicators: m²/person, <60m² flats,
                                   low-income share, education, employment, non-Western origin)
Plus exact Frederiksberg (0147) & neighbouring Greater Copenhagen municipalities from DAGI / dkciv.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..core.geo import extract_rings
from ..core.source import Source, SourceInfo

WFS = "https://wfs-kbhkort.kk.dk/k101/ows?service=WFS&version=1.0.0&request=GetFeature&outputFormat=application/json&srsName=EPSG:4326&typeName="
DKCIV_MUNIS = Path("/Users/vjx443/.gemini/antigravity/scratch/dkciv/data/raw/dk_boundaries/dk_municipalities.geojson")

LAYERS = {
    "bydel": "k101:bydel",
    "kvarter": "k101:kvarter",
    "traekrone": "k101:bydele_m_traekronedaekke",
    "stations": "k101:station_oversigtskort",
    "badesteder": "k101:badesteder",
    "lakes_kk": "k101:dp_soeer_vandloeb_f",
    "lakes_frb": "k101:soe_frberg",
    "cykelruter": "k101:cykelsti_ruter",
    "sok_area": "k101:sok_his_boligareal_pr_pers",
    "sok_u60": "k101:sok_his_boligareal_u_60m2",
    "sok_lowinc": "k101:sok_his_indkomst_lav",
    "sok_noedu": "k101:sok_his_uddannelse_ingen",
    "sok_outwork": "k101:sok_his_arbejdsmarked_udenfor",
    "sok_nonwest": "k101:sok_his_herkomst_ikke_vestlig",
}

NEIGHBOUR_MUNIS = {"0157", "0159", "0163", "0167", "0173", "0175", "0185", "0155"}


def _latest_prop(props: dict, prefix: str) -> float | None:
    best_yr, best_val = -1, None
    for k, v in props.items():
        if not k.lower().startswith(prefix.lower()) or v is None:
            continue
        digits = "".join(ch for ch in k if ch.isdigit())
        if len(digits) >= 4:
            yr = int(digits[-4:])
            try:
                fv = float(v)
            except (ValueError, TypeError):
                continue
            if yr > best_yr:
                best_yr, best_val = yr, fv
    return best_val


def _pt_lonlat(geom: dict) -> tuple[float, float] | None:
    if not geom:
        return None
    gt = geom.get("type")
    c = geom.get("coordinates")
    if gt == "Point" and c and len(c) >= 2:
        return float(c[0]), float(c[1])
    if gt == "MultiPoint" and c and len(c[0]) >= 2:
        return float(c[0][0]), float(c[0][1])
    rings = extract_rings(geom)
    if rings:
        pts = [p for r in rings for p in r]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return None


def _lines_from_geom(geom: dict) -> list[list[tuple[float, float]]]:
    if not geom:
        return []
    gt = geom.get("type")
    c = geom.get("coordinates") or []
    if gt == "LineString":
        return [[(float(p[0]), float(p[1])) for p in c]]
    if gt == "MultiLineString":
        return [[(float(p[0]), float(p[1])) for p in line] for line in c]
    return []


class CphGis(Source):
    info = SourceInfo(
        id="cph_gis",
        title="City of Copenhagen GIS WFS (KBHKort) & DAGI Frederiksberg Boundaries",
        publisher="Københavns Kommune (Teknik- og Miljøforvaltningen) & Dataforsyningen (DAGI)",
        homepage="https://kbhkort.kk.dk/",
        license="Danish Open Public Data Licence",
        description="Official Copenhagen districts (10 bydele), 67 neighbourhoods (kvarterer), 2024 tree canopy, "
        "Metro/S-tog stations, harbour baths, lakes/canals, cycle superhighways & sub-district socioeconomic roder, "
        "plus Frederiksberg & surrounding municipal boundaries.",
        used_for=[
            "11 Copenhagen & Frederiksberg districts and 68 neighbourhoods",
            "Lakes (Søerne), canals, parks, harbour baths & cycle superhighways",
            "Sub-district housing size, small flats, low-income, education & tree canopy lenses",
        ],
    )

    def fetch(self, force: bool = False) -> None:
        for name, layer in LAYERS.items():
            self.download(f"{WFS}{layer}", f"{name}.json", force=force, timeout=90)
        dst = self.raw_dir / "dk_municipalities.geojson"
        if not dst.exists() or force:
            if DKCIV_MUNIS.exists():
                shutil.copy2(DKCIV_MUNIS, dst)
            else:
                self.download("https://api.dataforsyningen.dk/kommuner?format=geojson", "dk_municipalities.geojson", force=force)

    def _load(self, fn: str) -> dict:
        return json.loads((self.raw_dir / fn).read_text(encoding="utf-8"))

    def process(self) -> dict:
        # 1. 10 Copenhagen districts + Frederiksberg Kommune
        bydele = []
        for f in self._load("bydel.json").get("features", []):
            p = f.get("properties") or {}
            bnr = int(p.get("bydel_nr") or 0)
            rings = extract_rings(f.get("geometry") or {})
            if bnr and rings:
                bydele.append({"bydel_nr": bnr, "name": p.get("navn") or f"Bydel {bnr}", "rings": rings})

        frb_rings = []
        neighbour_polys = []
        for f in self._load("dk_municipalities.geojson").get("features", []):
            p = f.get("properties") or {}
            raw_k = str(p.get("lau_1") or p.get("kode") or p.get("KOMKODE") or "").strip()
            kode = raw_k.zfill(4) if raw_k.isdigit() else raw_k
            navn = p.get("label_dk") or p.get("navn") or p.get("KOMNAVN") or kode
            rings = extract_rings(f.get("geometry") or {})
            if kode == "0147":
                frb_rings = rings
            elif kode in NEIGHBOUR_MUNIS and rings:
                neighbour_polys.append({"kode": kode, "name": navn, "rings": rings})
        if frb_rings:
            bydele.append({"bydel_nr": 11, "name": "Frederiksberg", "rings": frb_rings})

        # 2. 67 Copenhagen kvarterer + Frederiksberg
        kvarterer = []
        for f in self._load("kvarter.json").get("features", []):
            p = f.get("properties") or {}
            knr = str(p.get("kvarternr") or p.get("ogc_fid") or "")
            kname = (p.get("kvarternavn") or "").strip()
            rings = extract_rings(f.get("geometry") or {})
            if kname and rings:
                kvarterer.append({"id": knr, "name": kname, "rings": rings})
        if frb_rings:
            kvarterer.append({"id": "01470", "name": "Frederiksberg (KU Campus & Frederiksberg)", "rings": frb_rings})

        # 3. 2024 orthophoto tree canopy % per bydel
        tree_canopy: dict[int, float] = {}
        for f in self._load("traekrone.json").get("features", []):
            p = f.get("properties") or {}
            bnr = int(p.get("bydel_nr") or 0)
            yr = int(p.get("aar") or 0)
            val = p.get("andel_traekrone")
            if bnr and val is not None and (bnr not in tree_canopy or yr >= 2024):
                tree_canopy[bnr] = round(float(val) / 100.0, 4)

        # 4. Metro & S-tog stations
        stations = []
        for f in self._load("stations.json").get("features", []):
            p = f.get("properties") or {}
            pt = _pt_lonlat(f.get("geometry") or {})
            if not pt:
                continue
            lon, lat = pt
            if 12.45 <= lon <= 12.67 and 55.62 <= lat <= 55.74:
                stations.append({
                    "name": (p.get("navn") or "").strip(),
                    "type": (p.get("objekt_type") or "").strip(),
                    "muni": (p.get("kommune") or "").strip(),
                    "lon": round(lon, 5),
                    "lat": round(lat, 5),
                })

        # 5. Harbour baths & bathing zones
        baths = []
        for f in self._load("badesteder.json").get("features", []):
            p = f.get("properties") or {}
            pt = _pt_lonlat(f.get("geometry") or {})
            if not pt:
                continue
            lon, lat = pt
            nm = (p.get("navn") or "").strip()
            if nm and 12.46 <= lon <= 12.66 and 55.625 <= lat <= 55.735:
                baths.append({"name": nm, "type": p.get("type") or "Harbour bath", "lon": round(lon, 5), "lat": round(lat, 5)})

        # 6. Lakes & Canals (The Lakes / Søerne, Kastellet, Utterslev Mose, Frederiksberg Have)
        lakes = []
        for fn in ("lakes_kk.json", "lakes_frb.json"):
            for f in self._load(fn).get("features", []):
                rings = extract_rings(f.get("geometry") or {})
                if rings:
                    lakes.append({"rings": rings})

        # 7. Cycle superhighways & green bike routes
        bike_lines = []
        for f in self._load("cykelruter.json").get("features", []):
            for line in _lines_from_geom(f.get("geometry") or {}):
                if len(line) >= 2:
                    bike_lines.append(line)

        # 8. Sub-district socioeconomic roder (join all 6 SOK layers by rode id!)
        roder_map: dict[int, dict] = {}
        sok_spec = [
            ("sok_area.json", "gns_boligareal_pr_person", "sqm_per_person"),
            ("sok_u60.json", "boligareal_under_60", "small_flat_pct"),
            ("sok_lowinc.json", "lavindkomst", "low_income_pct"),
            ("sok_noedu.json", "ingen_uddannelse", "no_edu_pct"),
            ("sok_outwork.json", "udenfor_arbejdsmarked", "out_work_pct"),
            ("sok_nonwest.json", "ikke_vestlig", "non_west_pct"),
        ]
        for fn, pref, out_k in sok_spec:
            doc = self._load(fn)
            for f in doc.get("features", []):
                p = f.get("properties") or {}
                rid = int(p.get("rode") or p.get("roder") or p.get("id") or 0)
                if not rid:
                    continue
                if rid not in roder_map:
                    rings = extract_rings(f.get("geometry") or {})
                    if not rings:
                        continue
                    roder_map[rid] = {"rode": rid, "rings": rings}
                # Find latest numeric property matching prefix or any year-suffixed numeric column
                val = _latest_prop(p, pref)
                if val is None:
                    best_y = -1
                    for k, v in p.items():
                        if k in ("id", "rode", "roder", "ogc_fid", "fid") or v is None:
                            continue
                        digs = "".join(ch for ch in k if ch.isdigit())
                        if len(digs) >= 4:
                            yr = int(digs[-4:])
                            try:
                                fv = float(v)
                            except (ValueError, TypeError):
                                continue
                            if yr > best_y:
                                best_y, val = yr, fv
                if val is not None:
                    roder_map[rid][out_k] = round(val, 2)

        roder = list(roder_map.values())
        print(
            f"    CPH GIS: {len(bydele)} districts · {len(kvarterer)} neighbourhoods · "
            f"{len(stations)} Metro/S-tog stations · {len(baths)} baths · {len(lakes)} lake polys · "
            f"{len(bike_lines)} bike routes · {len(roder)} socioeconomic roder"
        )
        return {
            "vintage": "Københavns Kommune GIS WFS (KBHKort 2024–2026) & DAGI",
            "_files": [f"{k}.json" for k in LAYERS] + ["dk_municipalities.geojson"],
            "bydele": bydele,
            "neighbour_munis": neighbour_polys,
            "kvarterer": kvarterer,
            "tree_canopy": tree_canopy,
            "stations": stations,
            "baths": baths,
            "lakes": lakes,
            "bike_lines": bike_lines,
            "roder": roder,
        }
