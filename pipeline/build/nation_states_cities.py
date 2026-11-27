"""Build nation.json, states.json (11 Copenhagen+FRB districts), cities.json (18 KU Campuses & Hubs), resources.json."""

from __future__ import annotations

import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection, nearest_land
from ..core.hexgrid import HexGrid
from ..core.ku_meta import CAMPUS_HUBS, DISTRICTS, DISTRICT_BY_FIPS, KU_CAMPUSES, KU_FACULTIES
from ..core.store import load_interim, write_web

# Academic & Campus Sector Taxonomy (replaces industrial sectors for KU Campus View & Economy!)
INDUSTRIES = {
    "research_bio": "Biomedicine, Life & Protein Science",
    "research_phys": "Physics, Chemistry, Math & Quantum",
    "health_clin": "Clinical Medicine, Dentistry & Vet",
    "plant_env": "Plant, Food & Climate Sciences (PLEN)",
    "humanities": "Humanities, History & Languages",
    "social_law": "Social Sciences, Law & Theology",
    "it_data": "Computer Science, AI & Data (DIKU)",
    "admin_lib": "Libraries, Museums & University Ops",
}

YIELDS = [
    {"key": "food", "label": "Plant & Food", "emoji": "🌿", "color": "#87c959", "unit": "researchers", "description": "Plant, food, climate & veterinary researchers (PLEN, CPSC, FOOD, IGN, Vet)"},
    {"key": "production", "label": "Lab & Stem", "emoji": "⚗️", "color": "#e08748", "unit": "researchers", "description": "Biomedicine, physics, chemistry, quantum & clinical researchers (SCIENCE & SUND)"},
    {"key": "gold", "label": "Turnover", "emoji": "💰", "color": "#e8c55a", "unit": "DKK", "description": "Annual University of Copenhagen budget & external research grants (2025, om.ku.dk)"},
    {"key": "science", "label": "Papers / yr", "emoji": "🔬", "color": "#5aa8e8", "unit": "works/yr", "description": "Annual peer-reviewed OpenAlex scholarly output (16,658 KU works/yr)"},
    {"key": "culture", "label": "Hum & Law", "emoji": "🏛️", "color": "#c27be0", "unit": "scholars", "description": "Humanities, Law, Theology, Social Sciences, Museums & Libraries"},
]

RESOURCE_TYPES = [
    {"id": "biomass_chp", "name": "Biomass & WtE CHP", "category": "energy", "unit": "MW", "color": "#e08748", "source": "ku_sites", "description": "HOFOR woodchip CHP (Amagerværket) & CopenHill waste-to-energy warming Copenhagen & KU campuses."},
    {"id": "offshore_wind", "name": "Offshore wind", "category": "energy", "unit": "MW", "color": "#5aa8e8", "source": "ku_sites", "description": "Middelgrunden 40 MW citizen-owned offshore wind turbines right outside Copenhagen harbour."},
    {"id": "gas_plant", "name": "Urban CHP station", "category": "energy", "unit": "MW", "color": "#b88a58", "source": "ku_sites", "description": "Historic Copenhagen district-heating & grid stations (H.C. Ørsted Værket & Svanemølleværket)."},
    {"id": "solar", "name": "Campus solar & green lab", "category": "energy", "unit": "MW", "color": "#f0c850", "source": "ku_sites", "description": "KU sustainable lab buildings, CPSC greenhouses & rooftop solar arrays."},
    {"id": "water_tech", "name": "Cooling, harbour & sponge", "category": "mineral", "unit": "MW / ML/d", "color": "#45b5c4", "source": "ku_sites", "description": "HOFOR seawater cooling, Lynetten clean-harbour treatment & climate-resilient cloudburst quarters."},
]


def _yields(jobs: dict[str, int], budget_dkk: float, works_yr: int) -> dict[str, int]:
    return {
        "food": int(jobs.get("plant_env", 0)),
        "production": int(jobs.get("research_bio", 0) + jobs.get("research_phys", 0) + jobs.get("health_clin", 0)),
        "gold": int(round(budget_dkk)),
        "science": int(works_yr),
        "culture": int(jobs.get("humanities", 0) + jobs.get("social_law", 0) + jobs.get("admin_lib", 0)),
    }


def _ranks(items: list[dict], key_fn) -> list[int | None]:
    vals = [(i, key_fn(it)) for i, it in enumerate(items)]
    valid = sorted([(i, v) for i, v in vals if v is not None], key=lambda x: -x[1])
    out: list[int | None] = [None] * len(items)
    for rk, (i, _) in enumerate(valid, 1):
        out[i] = rk
    return out


def build() -> None:
    w = load_interim("_world")
    ku_doc = load_interim("ku_official")
    sites = load_interim("ku_sites")
    gis = load_interim("cph_gis")

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    county_arr = w["county"]
    reg_idx_by_fips = {f: i for i, f in enumerate(w["states"])}

    ku = ku_doc["ku"]
    ku_oa = ku_doc["ku_openalex"]
    muni_ctx = ku_doc["muni_context"]

    # --- 1. resources.json ---
    res_items = []
    for s in sites["energy_sites"]:
        x, y = proj(s["lon"], s["lat"])
        dfips = s["district"]
        abbr = DISTRICT_BY_FIPS[dfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips]) if s["type"] != "offshore_wind" else grid.cell_at(x, y)
        res_items.append({
            "type": s["type"], "name": s["name"], "x": round(x, 2), "y": round(y, 2), "cell": cell,
            "value": s["value"], "detail": s["detail"], "state": abbr,
        })
    type_by_id = {t["id"]: t for t in RESOURCE_TYPES}
    nat_res = {t["id"]: {"count": 0, "value": 0, "unit": t["unit"]} for t in RESOURCE_TYPES}
    st_res: dict[str, dict] = defaultdict(dict)
    for it in res_items:
        tid, val, st = it["type"], it["value"] or 0, it["state"]
        nat_res[tid]["count"] += 1
        nat_res[tid]["value"] += val
        st_res[st].setdefault(tid, {"count": 0, "value": 0, "unit": type_by_id[tid]["unit"]})
        st_res[st][tid]["count"] += 1
        st_res[st][tid]["value"] += val

    write_web("resources.json", {
        "types": RESOURCE_TYPES,
        "items": res_items,
        "summary": {
            "note": "Copenhagen district heating (Amagerværket BIO4 & CopenHill), Middelgrunden offshore wind, seawater cooling & KU green lab infrastructure.",
            "national": nat_res,
            "states": dict(st_res),
        },
    })

    # --- 2. nation.json (University of Copenhagen + Copenhagen/Frederiksberg context) ---
    tot_jobs = Counter()
    for h in CAMPUS_HUBS:
        if h["campus"] in ("north", "city", "frederiksberg", "south"):
            for k, v in h["industries"].items():
                tot_jobs[k] += v
    # Normalise job mix cleanly to KU's exact 10,738 FTE staff!
    raw_j = sum(tot_jobs.values()) or 1
    ku_jobs = {k: int(round(ku["total_fte"] * tot_jobs[k] / raw_j)) for k in INDUSTRIES}

    ku_turnover = ku["turnover_dkk"]
    # Apportion KU's 11.56B DKK turnover across our 8 academic sectors cleanly
    ku_gdp_by_ind = {k: int(round(ku_turnover * ku_jobs[k] / max(1, sum(ku_jobs.values())))) for k in INDUSTRIES}
    ku_works_yr = ku_oa["works_2025"] or 16658

    nation_doc = {
        "vintage": "University of Copenhagen 2025 (om.ku.dk: 36,758 students · 10,738 FTE · 11.56B kr.) & OpenAlex",
        "year": 2025,
        "gdp_vintage": "Københavns Universitet Annual Accounts 2025 (11.56B DKK turnover · 4.19B DKK external grants)",
        "nation": {
            "population": ku["students_total"],
            "total_population": sum(d["pop_2025"] for d in DISTRICTS),
            "employed": ku["total_fte"],
            "yields": _yields(ku_jobs, ku_turnover, ku_works_yr),
            "jobs": ku_jobs,
            "median_income": muni_ctx["101"]["income"],
            "median_rent": None,
            "home_value": muni_ctx["101"]["home_value"],
            "unemployment": 0.032,  # Greater CPH academic low unemployment / dropout indicator context
            "rent_burden": None,
            "gdp": ku_turnover,
            "gdp_year": 2025,
            "gdp_by_industry": ku_gdp_by_ind,
            "growth": 0.047,  # Turnover growth 2024->2025 (11.04B -> 11.56B = +4.7%!)
            "growth_years": [2024, 2025],
        },
        "yields": YIELDS,
        "industries": INDUSTRIES,
        "gdp_industries": INDUSTRIES,
    }
    write_web("nation.json", nation_doc)

    # --- 3. cities.json (18 KU Campuses, Sub-Precincts & Academic Partner Hubs!) ---
    # Map each hub to its exact cell and surrounding footprint (~0.45 km radius for main campuses, ~0.25 km for sub-hubs)
    cities_out = []
    # Deduplicate overlapping district footprints softly; each campus still gets its crisp own hex cluster
    main_ids = {"ku-city", "ku-north", "ku-frederiksberg", "ku-south"}
    for h in CAMPUS_HUBS:
        x, y = proj(h["lon"], h["lat"])
        dfips = h["district"]
        dmeta = DISTRICT_BY_FIPS[dfips]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips])
        rad = 0.42 if h["id"] in main_ids else 0.22
        fp = [
            i for i in range(grid.size)
            if owner[i] >= 0 and math.hypot(grid.center(*grid.col_row(i))[0] - x, grid.center(*grid.col_row(i))[1] - y) <= rad
        ]
        if cell not in fp:
            fp.append(cell)
        kv_ids = sorted({w["kv_codes"][county_arr[i]] for i in fp if county_arr[i] >= 0})
        if not kv_ids:
            kv_ids = [w["kv_codes"][0]]

        community = h["students"] + h["phds"] + h["vip"] + h["tap"]
        staff = h["vip"] + h["tap"]
        budget_dkk = int(h["budget_mdkk"] * 1e6)
        works_yr = max(80, int(round(h["works"] * 0.052)))
        inds = h["industries"]
        s_ind = sum(inds.values()) or 1
        gdp_by_ind = {k: int(round(budget_dkk * v / s_ind)) for k, v in inds.items()}
        m_ctx = muni_ctx["147"] if dfips == "11" else muni_ctx["101"]

        cities_out.append({
            "id": h["id"],
            "name": h["name"],
            "full": h["full"],
            "states": [dmeta["abbr"]],
            "capital": h["capital"],
            "metro": h["id"] in main_ids or h["campus"] in ("north", "city", "frederiksberg", "south"),
            "campus": h["campus"],
            "cell": cell,
            "x": round(x, 2),
            "y": round(y, 2),
            "footprint": sorted(fp),
            "counties": kv_ids,
            "population": community,
            "students": h["students"],
            "phds": h["phds"],
            "employed": staff,
            "gdp": budget_dkk,
            "gdp_year": 2025,
            "gdp_estimated": False,
            "gdp_by_industry": gdp_by_ind,
            "jobs": inds,
            "yields": _yields(inds, budget_dkk, works_yr),
            "median_income": m_ctx["income"],
            "median_rent": None,
            "home_value": m_ctx["home_value"],
            "unemployment": 0.025 if h["campus"] in ("north", "frederiksberg") else 0.035,
            "rent_burden": None,
            "growth": 0.047,
            "growth_years": [2024, 2025],
            "pop_series": [{"year": 2021, "value": int(round(community * 0.96))}, {"year": 2025, "value": community}],
            "metro_station": h["metro"],
            "bike_frue_min": h["bike_frue_min"],
            "primary_field": h["primary_field"],
        })

    # Sort: capital first, then main campuses, then community size descending
    cities_out.sort(key=lambda c: (-1 if c["capital"] else 0, -1 if c["id"] in main_ids else 0, -c["population"]))

    # Ranks & peers
    for k, fn in [
        ("population", lambda c: c["population"]),
        ("gdp", lambda c: c["gdp"]),
        ("gdp_per_capita", lambda c: c["gdp"] / max(1, c["population"])),
        ("food", lambda c: c["yields"]["food"]),
        ("production", lambda c: c["yields"]["production"]),
        ("gold", lambda c: c["yields"]["gold"]),
        ("science", lambda c: c["yields"]["science"]),
        ("culture", lambda c: c["yields"]["culture"]),
    ]:
        rks = _ranks(cities_out, fn)
        for c, rk in zip(cities_out, rks):
            c.setdefault("ranks", {})[k] = rk
    for c in cities_out:
        peers = sorted([o for o in cities_out if o["id"] != c["id"]], key=lambda o: abs(o["population"] - c["population"]))
        c["peers"] = [o["id"] for o in peers[:5]]
    write_web("cities.json", cities_out)

    # --- 4. states.json (11 Copenhagen & Frederiksberg Districts) ---
    pct_keys = ["forest", "crop", "pasture", "grass", "shrub", "wetland", "developed"]
    states_out = []
    for si, d in enumerate(DISTRICTS):
        abbr = d["abbr"]
        cells = [i for i in range(grid.size) if owner[i] == si]
        n_c = max(1, len(cells))
        land = {k: round(sum(w["pct"][k][i] for i in cells) / (n_c * 100.0), 4) for k in pct_keys}
        d_hubs = [c for c in cities_out if abbr in c["states"]]
        d_jobs = {k: sum(c["jobs"].get(k, 0) for c in d_hubs) or int(d["pop_2025"] * 0.005) for k in INDUSTRIES}
        d_emp = sum(c["employed"] for c in d_hubs) or int(d["pop_2025"] * 0.55)
        d_budget = sum(c["gdp"] for c in d_hubs) or int(d["pop_2025"] * 18000)
        d_works = sum(c["yields"]["science"] for c in d_hubs) or 120
        d_gdp_ind = {k: int(round(d_budget * d_jobs[k] / max(1, sum(d_jobs.values())))) for k in INDUSTRIES}
        m_ctx = muni_ctx["147"] if d["muni"] == "147" else muni_ctx["101"]
        # Energy by type
        ebt = {tid: v["value"] for tid, v in st_res.get(abbr, {}).items() if type_by_id[tid]["unit"] == "MW"}
        states_out.append({
            "fips": d["fips"], "abbr": abbr, "name": d["name"],
            "population": d["pop_2025"],
            "employed": d_emp,
            "gdp": d_budget, "gdp_year": 2025, "gdp_by_industry": d_gdp_ind,
            "jobs": d_jobs,
            "yields": _yields(d_jobs, d_budget, d_works),
            "median_income": m_ctx["income"],
            "median_rent": None,
            "home_value": m_ctx["home_value"],
            "unemployment": 0.032,
            "rent_burden": None,
            "growth": 0.025,
            "growth_years": [2021, 2025],
            "land": land,
            "energy": {"total": sum(ebt.values()), "by_type": ebt},
        })
    for k, fn in [
        ("population", lambda s: s["population"]),
        ("gdp", lambda s: s["gdp"]),
        ("food", lambda s: s["yields"]["food"]),
        ("production", lambda s: s["yields"]["production"]),
        ("gold", lambda s: s["yields"]["gold"]),
        ("science", lambda s: s["yields"]["science"]),
        ("culture", lambda s: s["yields"]["culture"]),
    ]:
        rks = _ranks(states_out, fn)
        for s, rk in zip(states_out, rks):
            s.setdefault("ranks", {})[k] = rk
    write_web("states.json", states_out)
    print(f"    KU 2025: {ku['students_total']:,} students · {ku['total_fte']:,} FTE · {ku_turnover/1e9:.2f}B DKK · 11 districts · {len(cities_out)} campus hubs")
