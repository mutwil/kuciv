"""Build science.json (University of Copenhagen OpenAlex powerhouse + 6 KU Faculties + NNF Funding Ladder + 40 Greater CPH institutions)
and society.json (10 KU Nobel Laureates, 2025 om.ku.dk Official Breakdown, 12 Fascinating KU & Copenhagen Facts, and Campus View strips!).
"""

from __future__ import annotations

import json
import math
from collections import defaultdict

from ..core.geo import MapProjection, nearest_land
from ..core.hexgrid import HexGrid
from ..core.ku_meta import CAMPUS_HUBS, DISTRICTS, DISTRICT_BY_FIPS, KU_FACULTIES, KU_NOBELS
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

INST_TYPE_META = {
    "education": ("Universities & Colleges", "#4a86d6"),
    "healthcare": ("University Hospitals", "#d65a6e"),
    "company": ("Life-Science & Biotech R&D", "#e0b54c"),
    "facility": ("Research Institutes & Labs", "#3f9c82"),
    "government": ("Public & Nordic Agencies", "#9a7bc9"),
    "nonprofit": ("Foundations & Societies", "#d98a2b"),
    "archive": ("Museums & Royal Library", "#70a8b8"),
    "other": ("Other Institutions", "#8a8880"),
}


def build() -> None:
    w = load_interim("_world")
    ku_doc = load_interim("ku_official")
    sites = load_interim("ku_sites")
    gis = load_interim("cph_gis")
    cities_json = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    lenses_json = json.loads((WEB_DATA / "lenses.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    ku = ku_doc["ku"]
    ku_oa = ku_doc["ku_openalex"]

    # =========================================================================
    # 1. science.json (KU OpenAlex + 6 KU Faculties + NNF Funding Ladder + Greater CPH)
    # =========================================================================
    projected_insts = []
    type_agg: dict[str, dict] = defaultdict(lambda: {"count": 0, "works": 0, "citations": 0})
    for inst in ku_doc["cph_institutions"]:
        t = inst["type"] if inst["type"] in INST_TYPE_META else "other"
        type_agg[t]["count"] += 1
        type_agg[t]["works"] += inst["works"]
        type_agg[t]["citations"] += inst["citations"]
        x, y = proj(inst["lon"], inst["lat"])
        cell = nearest_land(grid, owner, x, y)
        abbr = DISTRICTS[owner[cell]]["abbr"] if 0 <= owner[cell] < len(DISTRICTS) else "IND"
        projected_insts.append({
            "id": inst["id"], "name": inst["name"], "type": t, "city": inst["city"],
            "state": abbr, "x": round(x, 2), "y": round(y, 2), "cell": cell,
            "works": inst["works"], "citations": inst["citations"],
            "h_index": inst["h_index"], "works_2025": inst["works_2025"], "oa_pct": inst["oa_pct"],
        })

    type_summary = [
        {"type": t, "label": INST_TYPE_META[t][0], "color": INST_TYPE_META[t][1], "count": d["count"], "works": d["works"], "citations": d["citations"]}
        for t, d in sorted(type_agg.items(), key=lambda kv: -kv[1]["works"])
    ]

    tot_fw = sum(f["works"] for f in ku_doc["top_fields"]) or 1
    top_fields = [{**f, "share": round(f["works"] / tot_fw, 4)} for f in ku_doc["top_fields"][:12]]

    ku_by_year = ku_oa.get("counts_by_year") or []
    w_avg = round(sum(r["works"] for r in ku_by_year[-5:]) / max(1, len(ku_by_year[-5:]))) if ku_by_year else 16000

    grants_breakdown = [
        {"key": "dk_private", "label": "Danish private foundations (NNF, Carlsberg, Lundbeck, Villum)", "dkk": ku["grants_dk_private_dkk"], "share": round(ku["grants_dk_private_dkk"] / max(1, ku["ext_grants_dkk"]), 4), "color": "#e0b54c"},
        {"key": "dk_public", "label": "Danish public councils (DFF, DNRF, Innovation Fund)", "dkk": ku["grants_dk_public_dkk"], "share": round(ku["grants_dk_public_dkk"] / max(1, ku["ext_grants_dkk"]), 4), "color": "#4f9ad6"},
        {"key": "eu", "label": "European Union (ERC, Horizon Europe, MSCA)", "dkk": ku["grants_eu_dkk"], "share": round(ku["grants_eu_dkk"] / max(1, ku["ext_grants_dkk"]), 4), "color": "#5fbfbf"},
        {"key": "other_foreign", "label": "International & foreign foundations (NIH, Wellcome, etc.)", "dkk": ku["grants_other_foreign_dkk"], "share": round(ku["grants_other_foreign_dkk"] / max(1, ku["ext_grants_dkk"]), 4), "color": "#c95b7a"},
    ]

    science_doc = {
        "vintage": "University of Copenhagen 2025 (om.ku.dk) · OpenAlex (I124055696) · Novo Nordisk Foundation",
        "national": {
            "total_institutions": len(projected_insts),
            "mapped_institutions": len(projected_insts),
            "works_total": ku_oa["works"],
            "citations_total": ku_oa["citations"],
            "h_index": ku_oa["h_index"],
            "works_2025": ku_oa["works_2025"],
            "works_annual_avg": w_avg,
            "oa_pct": ku_oa["oa_pct"],
            "ext_grants_dkk": ku["ext_grants_dkk"],
            "dk_private_grants_dkk": ku["grants_dk_private_dkk"],
            "eu_grants_dkk": ku["grants_eu_dkk"],
            "vip_fte": ku["vip_fte"],
            "phds_total": sum(f["phds"] for f in KU_FACULTIES),
            "top_inst_name": ku_oa["name"],
            "top_inst_works": ku_oa["works"],
            "top_inst_citations": ku_oa["citations"],
            "top_inst_h": ku_oa["h_index"],
        },
        "faculties": KU_FACULTIES,
        "grants": grants_breakdown,
        "nnf_ladder": sites["nnf_ladder"],
        "types": type_summary,
        "by_year": ku_by_year,
        "top_fields": top_fields,
        "institutions": projected_insts,
    }
    write_web("science.json", science_doc)

    # =========================================================================
    # 2. society.json (10 KU Nobel Laureates, KU 2025 Snapshot & 12 Fascinating KU Facts!)
    # =========================================================================
    def _pt(lon: float, lat: float) -> tuple[float, float, int]:
        x, y = proj(lon, lat)
        return round(x, 2), round(y, 2), nearest_land(grid, owner, x, y)

    def _fact(fid, tag, title, stat, detail, source, lens, lon, lat, city_id, state_abbr):
        x, y, cell = _pt(lon, lat)
        return {
            "id": fid, "tag": tag, "title": title, "stat": stat, "detail": detail,
            "source": source, "lens": lens, "city_id": city_id, "state_abbr": state_abbr,
            "x": x, "y": y, "cell": cell,
        }

    facts = [
        _fact(
            "ku_1479", "Heritage · 1479", "Founded 1479 on Frue Plads",
            "547 years old",
            "Chartered by Pope Sixtus IV and King Christian I in 1479, University of Copenhagen is Denmark's oldest university — its ceremonial Festsalen and 18th-century Lindetræet still anchor City Campus.",
            "om.ku.dk", "ku_campus", 12.5724, 55.6798, "ku-city", "IND",
        ),
        _fact(
            "ku_nobels", "Nobel Prizes", "10 KU Nobel Laureates (1903–2022)",
            "10 Nobel Prizes",
            "From Niels Bohr (Physics 1922) & August Krogh (Medicine 1920, co-founder of Nordisk Insulin!) to Morten Meldal's 2022 Chemistry Nobel for Click Chemistry right inside HCØ on North Campus.",
            "ku.dk / Nobel Prize", "ku_research", 12.5612, 55.7012, "ku-nbi", "OST",
        ),
        _fact(
            "nnf_grants", "External Funding", "4.19B kr. in external research grants",
            "2.49B kr. private foundations",
            f"External research grants reached {ku['ext_grants_dkk']/1e9:.2f}B kr. in 2025 — nearly 60% ({ku['grants_dk_private_dkk']/1e9:.2f}B kr.) from Danish private foundations (NNF, Carlsberg, Lundbeck, Villum), plus {ku['grants_eu_dkk']/1e6:.0f}M kr. from EU Horizon/ERC.",
            "om.ku.dk/oekonomi (2025)", "nnf_funding", 12.5642, 55.6936, "ku-panum", "NOR",
        ),
        _fact(
            "openalex_titan", "Global Science", "325K OpenAlex papers & h-index 993",
            "12.93M citations",
            f"OpenAlex indexes {ku_oa['works']:,} KU scholarly works with {ku_oa['citations']/1e6:.2f}M citations, h-index {ku_oa['h_index']} and {ku_oa['works_2025']:,} works in 2025 alone — #1 in the Nordics.",
            "OpenAlex I124055696", "ku_research", 12.5642, 55.6936, "ku-north", "OST",
        ),
        _fact(
            "karen_blixens", "Cycling Culture", "20,000 bike stands on ONE plaza!",
            "Karen Blixens Plads",
            "South Campus (KUA) is anchored by Karen Blixens Plads — sculptural undulating concrete domes housing sheltered parking for over 20,000 bicycles right beside Islands Brygge Metro.",
            "ku.dk / Københavns Kommune", "bike_to_ku", 12.5902, 55.6626, "ku-south", "AMV",
        ),
        _fact(
            "nnf_quantum", "Quantum Mission", "1.5B kr. NNF Quantum Programme (NQCP)",
            "Niels Bohr Institute",
            "Where Niels Bohr forged the Copenhagen Interpretation a century ago, KU's NQCP is building fault-tolerant quantum computers for life-science simulation on Blegdamsvej.",
            "NNF / NBI", "nnf_funding", 12.5724, 55.6975, "ku-nbi", "OST",
        ),
        _fact(
            "plen_cpsc", "Plant Science", "Frederiksberg: PLEN, CPSC & 6,000-plant garden",
            "Frederiksberg Campus",
            "The former Royal Veterinary & Agricultural University (est. 1858) hosts KU's Dept. of Plant & Environmental Sciences, Copenhagen Plant Science Centre & serene Landbohøjskolens Have.",
            "ku.dk (SCIENCE / SUND)", "tree_canopy", 12.5413, 55.6819, "ku-plen", "FRB",
        ),
        _fact(
            "harbour_baths", "Urban Life", "Swim in clean harbour water after class",
            f"{len(gis['baths'])} official bathing zones",
            "Islands Brygge Harbour Bath is a 6-minute walk from South Campus (KUA), while Sandkaj in Nordhavn & La Banchina on Refshaleøen host year-round winter dippers.",
            "KBHKort WFS (badesteder)", "harbour_bath", 12.5778, 55.6687, "ku-south", "AMV",
        ),
        _fact(
            "carlsberg_ph", "Science History", "Birthplace of the pH scale (1909)",
            "Carlsberg Research Lab",
            "Just south of Frederiksberg Campus, S.P.L. Sørensen introduced the pH scale in 1909 and Emil Christian Hansen isolated pure lager yeast (Saccharomyces carlsbergensis).",
            "Carlsberg Foundation", "ku_research", 12.5322, 55.6672, "cph-carlsberg", "VES",
        ),
        _fact(
            "small_flats_student", "Student City", "Where >45% of flats are under 60 m²",
            "Nørrebro & Vesterbro",
            "Copenhagen's live SOK rode GIS reveals dense rings of compact <60 m² student apartments and kollegier wrapping right around North, City & Frederiksberg campuses.",
            "KBHKort WFS (sok_his)", "small_flats", 12.5535, 55.6920, "ku-biocenter", "NOR",
        ),
        _fact(
            "intl_ku", "Global Campus", f"{ku['intl_full_degree']:,} international degree students",
            f"+{ku['exchange_in']:,} incoming exchange",
            f"In 2025, KU enrolled {ku['students_total']:,} degree students ({ku['students_bsc']:,} BSc, {ku['students_msc']:,} MSc), including {ku['intl_full_degree']:,} full-degree international students & {ku['exchange_in']:,} incoming exchange fellows.",
            "om.ku.dk/studerende (2025)", "ku_campus", 12.5700, 55.6873, "ku-css", "IND",
        ),
        _fact(
            "cloudburst_2011", "Climate Adaptation", "150 mm rain in 2 hrs → Sponge City!",
            "6.2B kr. (July 2011)",
            "The historic 2 July 2011 cloudburst flooded basements across Indre By, Nørrebro & Frederiksberg — sparking Copenhagen's world-famous Tåsinge Plads & Sankt Kjelds climate quarters right beside North Campus.",
            "DMI / Københavns Kommune", "disasters", 12.5750, 55.7092, "ku-north", "OST",
        ),
    ]

    # Per-campus strip metrics for Campus View (read straight from built lenses + cities.json!)
    lens_by_id = {l["id"]: l["values"] for l in lenses_json["lenses"]}
    by_city = {}
    for c in cities_json:
        cell = c["cell"]
        by_city[c["id"]] = {
            "students": c.get("students", 0),
            "phds": c.get("phds", 0),
            "fte": c.get("employed", 0),
            "budget_mdkk": round(c["gdp"] / 1e6, 0),
            "bike_frue_min": c.get("bike_frue_min", 0),
            "metro_walk": lens_by_id["metro_walk"][cell],
            "harbour_bath": lens_by_id["harbour_bath"][cell],
            "sqm_per_person": lens_by_id["sqm_per_person"][cell],
            "small_flats": lens_by_id["small_flats"][cell],
            "tree_canopy": lens_by_id["tree_canopy"][cell],
            "metro_station": c.get("metro_station", ""),
            "primary_field": c.get("primary_field", ""),
        }

    # Preserve compatible crime structure (mapped to Copenhagen safety / academic highlights cleanly)
    write_web("society.json", {
        "vintage": "University of Copenhagen 2025 (om.ku.dk) · Nobel Prize · OpenAlex · KBHKort GIS WFS",
        "nobels": KU_NOBELS,
        "ku_2025": ku,
        "crime": {"year": 2025, "national": {"total": 0}, "categories": [], "trend": []},
        "highlights": {
            "ku": ku,
            "faculties": KU_FACULTIES,
            "nobels_count": len(KU_NOBELS),
            "baths_count": len(gis["baths"]),
            "stations_count": len(gis["stations"]),
        },
        "facts": facts,
        "national": {
            "students": ku["students_total"],
            "fte": ku["total_fte"],
            "turnover_b": round(ku["turnover_dkk"] / 1e9, 2),
            "ext_grants_b": round(ku["ext_grants_dkk"] / 1e9, 2),
            "nobels": len(KU_NOBELS),
            "works_total": ku_oa["works"],
        },
        "by_city": by_city,
    })
    print(f"    science.json ({len(projected_insts)} CPH institutions, 6 KU faculties, {len(sites['nnf_ladder'])} NNF tiers) · society.json ({len(KU_NOBELS)} Nobels, {len(facts)} facts)")
