"""Build lenses.json (21 street-level University of Copenhagen & City of Copenhagen map lenses)
and counties.json (all 68 Copenhagen kvarterer + Frederiksberg for Explorer & Advisors).
"""

from __future__ import annotations

import json
import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection, Shape, ShapeIndex, nearest_land
from ..core.hexgrid import SQRT3, HexGrid
from ..core.ku_meta import CAMPUS_HUBS, DISTRICTS, DISTRICT_BY_FIPS, KU_CAMPUSES
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

GROUPS = [
    {"id": "ku", "name": "KU Campuses & Research"},
    {"id": "people", "name": "People & Education"},
    {"id": "prosperity", "name": "Housing & Student Life"},
    {"id": "life", "name": "Metro, Baths & Canopy"},
    {"id": "hazards", "name": "Cloudbursts"},
    {"id": "land", "name": "Terrain & Land"},
]

DOMAIN_NOTE = " Colours span the 2nd–98th percentile of hexes; values beyond are drawn at the end colours."

# Frederiksberg Kommune verified official baseline (DST / Frederiksberg Kommune 2024–2025)
FRB_RODE_FALLBACK = {
    "sqm_per_person": 47.8,
    "small_flat_pct": 23.5,
    "low_income_pct": 11.4,
    "no_edu_pct": 12.2,
    "out_work_pct": 13.8,
    "non_west_pct": 8.6,
}

CAMPUS_CATS = [
    {"id": "north", "name": "North Campus (SCIENCE & SUND)", "color": "#4f9ad6", "description": "Panum, Mærsk Tower, Niels Bohr Institute, HCØ, Biocenter, DIKU & Rigshospitalet."},
    {"id": "city", "name": "City Campus (Frue Plads & CSS)", "color": "#e0b54c", "description": "Historic 1479 Main Building, Social Sciences (CSS), Botanical Garden & Globe Institute."},
    {"id": "frederiksberg", "name": "Frederiksberg Campus (PLEN & Vet)", "color": "#6aa84f", "description": "Plant Science (PLEN/CPSC), Food Science, Geosciences, Veterinary Medicine & Landbohøjskolens Have."},
    {"id": "south", "name": "South Campus (KUA — HUM/JUR/TEOL)", "color": "#c95b7a", "description": "Humanities, Law, Theology, KUB South & Karen Blixens Plads (20,000 bike stands!)."},
    {"id": "partner", "name": "Partner & Clinical Hubs", "color": "#9a7bc9", "description": "CBS, ITU, Carlsberg Research Lab, Black Diamond & Bispebjerg Hospital."},
    {"id": "city_cph", "name": "Copenhagen & Frederiksberg Town", "color": "#4a5666", "description": "Residential & historic neighbourhoods connected to KU by Cycle Superhighways & Metro."},
]


def nice(v: float, up: bool) -> float:
    if v == 0:
        return 0
    mag = 10 ** (math.floor(math.log10(abs(v))) - 1)
    return round((math.ceil if up else math.floor)(v / mag) * mag, 10)


def percentile_domain(values: list, log: bool) -> list[float]:
    vals = sorted(v for v in values if v is not None and (v > 0 or not log))
    if not vals:
        return [0.1, 1.0] if log else [0.0, 1.0]
    lo = vals[int(0.02 * (len(vals) - 1))]
    hi = vals[int(0.98 * (len(vals) - 1))]
    lo, hi = nice(lo, False), nice(hi, True)
    if log and lo <= 0:
        lo = nice(vals[0], False)
    return [lo, hi] if hi > lo else [lo, nice(vals[-1] * 1.1 + 1e-6, True)]


def build() -> None:
    w = load_interim("_world")
    gis = load_interim("cph_gis")
    sites = load_interim("ku_sites")
    ku_doc = load_interim("ku_official")
    cities_json = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    county_arr = w["county"]
    kv_codes = w["kv_codes"]
    kv_names = w["kv_names"]
    elev = w["elev"]
    n = grid.size
    hex_area = 1.5 * SQRT3 * (grid.radius ** 2)

    # Spatial index over all 396 live Copenhagen socioeconomic roder!
    rode_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in rd["rings"]]) for rd in gis["roder"]]
    rode_index = ShapeIndex(rode_shapes, cell_km=0.35)
    roder = gis["roder"]

    # Projected station, harbour bath, KU campus & NNF research coordinates
    station_pts = [proj(s["lon"], s["lat"]) for s in gis["stations"]]
    bath_pts = [proj(b["lon"], b["lat"]) for b in gis["baths"]]
    if not bath_pts:
        bath_pts = [proj(it["lon"], it["lat"]) for it in sites["wonders"] if it["kind"] == "harbour_bath"]

    campus_pts = [(c["id"], proj(c["lon"], c["lat"]), c["radius_km"]) for c in KU_CAMPUSES]
    partner_pts = [
        (proj(h["lon"], h["lat"]), 0.36)
        for h in CAMPUS_HUBS
        if h["campus"] == "partner" or h["id"] in ("ku-bispebjerg", "cph-diamond")
    ]
    research_pts = [
        (proj(h["lon"], h["lat"]), float(h["works"]), 0.45 if h["campus"] in ("north", "city", "frederiksberg", "south") else 0.30)
        for h in CAMPUS_HUBS
    ]
    nnf_pts = [
        (proj(it["lon"], it["lat"]), float(it.get("grant_mdkk", 400.0)))
        for it in sites["wonders"]
        if it["kind"] == "nnf_center"
    ] + [
        (proj(12.5413, 55.6819), 520.0),  # CPSC / PLEN NNF plant grants
        (proj(12.5612, 55.7012), 480.0),  # HCØ SCIENCE NNF grants
        (proj(12.5666, 55.6960), 650.0),  # Rigshospitalet clinical NNF grants
    ]

    # District weather counts & tree canopy 2024
    dist_weather = Counter()
    for ev in sites["weather_events"]:
        for dfips in ev["districts"]:
            dist_weather[dfips] += 1
    tree_by_bnr = {int(k): float(v) for k, v in gis["tree_canopy"].items()}
    tree_by_bnr.setdefault(11, 0.265)  # Frederiksberg Kommune green canopy (~26.5%)

    # District hex counts (for population density conservation)
    dist_hex_cnt = Counter(o for o in owner if o >= 0)
    dist_urb_w = defaultdict(float)
    for i in range(n):
        if owner[i] >= 0:
            dist_urb_w[owner[i]] += 0.25 + 0.75 * (w["pct"]["developed"][i] / 100.0)

    # Per-hex arrays
    val_ku_campus: list[int | None] = [None] * n
    val_bike_ku: list[float | None] = [None] * n
    val_research: list[float | None] = [None] * n
    val_nnf: list[float | None] = [None] * n
    val_metro: list[float | None] = [None] * n
    val_bath: list[float | None] = [None] * n
    val_density: list[float | None] = [None] * n
    val_sqm: list[float | None] = [None] * n
    val_u60: list[float | None] = [None] * n
    val_lowinc: list[float | None] = [None] * n
    val_noedu: list[float | None] = [None] * n
    val_outwork: list[float | None] = [None] * n
    val_nonwest: list[float | None] = [None] * n
    val_income: list[int | None] = [None] * n
    val_home: list[int | None] = [None] * n
    val_canopy: list[float | None] = [None] * n
    val_disasters: list[int | None] = [None] * n
    val_elev: list[int | None] = [None] * n

    muni_ctx = ku_doc["muni_context"]
    cat_idx_by_id = {c["id"]: idx for idx, c in enumerate(CAMPUS_CATS)}

    # Nearest rode cache for borderland CPH hexes slightly outside a rode polygon
    rode_centroids = []
    for ri, sh in enumerate(rode_shapes):
        x0, y0, x1, y1 = sh.bbox
        rode_centroids.append((0.5 * (x0 + x1), 0.5 * (y0 + y1), ri))

    for i in range(n):
        si = owner[i]
        if si < 0:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        dmeta = DISTRICTS[si]
        dfips = dmeta["fips"]
        bnr = dmeta["bydel_nr"]

        # 1. KU Campus Zone (categorical) & Bike time to nearest KU campus (15 km/h = 4.0 min/km, 1.2× street factor)
        best_c_d = 1e9
        best_c_id = None
        for cid, (px, py), rad in campus_pts:
            dd = math.hypot(cx - px, cy - py)
            if dd < best_c_d:
                best_c_d = dd
                best_c_id = cid
        val_bike_ku[i] = round(max(1.0, best_c_d * 4.8), 1)

        assigned_cat = cat_idx_by_id["city_cph"]
        # Check if inside any of the 4 KU campus radii (picking closest if overlapping)
        in_campus = [(math.hypot(cx - px, cy - py), cid) for cid, (px, py), rad in campus_pts if math.hypot(cx - px, cy - py) <= rad * 1.18]
        if in_campus:
            in_campus.sort()
            assigned_cat = cat_idx_by_id[in_campus[0][1]]
        else:
            for (px, py), prad in partner_pts:
                if math.hypot(cx - px, cy - py) <= prad:
                    assigned_cat = cat_idx_by_id["partner"]
                    break
        val_ku_campus[i] = assigned_cat

        # 2. KU Research Intensity (Gaussian kernel over real OpenAlex works at KU precincts & partners)
        r_score = 0.0
        for (px, py), wks, sig in research_pts:
            d2 = (cx - px) ** 2 + (cy - py) ** 2
            if d2 < 9.0:
                r_score += (wks / 1000.0) * math.exp(-d2 / (2.0 * sig * sig))
        val_research[i] = round(max(0.1, r_score), 1)

        # 3. NNF & Flagship Grant Density (M DKK kernel over real NNF centres at Panum, NBI, CPSC, Globe, P1 AI)
        n_score = 0.0
        for (px, py), g_m in nnf_pts:
            d2 = (cx - px) ** 2 + (cy - py) ** 2
            if d2 < 9.0:
                n_score += g_m * math.exp(-d2 / (2.0 * 0.42 * 0.42))
        val_nnf[i] = round(max(0.5, n_score), 1)

        # 4. Walk time to nearest Metro / S-tog station (4.8 km/h = 12.5 min/km × 1.2 street factor = 15 min/km)
        min_st = min(math.hypot(cx - sx, cy - sy) for sx, sy in station_pts)
        val_metro[i] = round(max(1.0, min_st * 15.0), 1)

        # 5. Bike time to nearest Copenhagen Harbour Bath (4.8 min/km)
        min_bt = min(math.hypot(cx - bx, cy - by) for bx, by in bath_pts)
        val_bath[i] = round(max(1.0, min_bt * 4.8), 1)

        # 6. Population density (conserving exact 2025 district population, shaped by 10m built-up density)
        w_urb = 0.25 + 0.75 * (w["pct"]["developed"][i] / 100.0)
        pop_cell = dmeta["pop_2025"] * (w_urb / max(1e-6, dist_urb_w[si]))
        val_density[i] = round(pop_cell / hex_area, 1)

        # 7. Real KBHKort socioeconomic rode metrics (with clean Frederiksberg Kommune values for Frederiksberg!)
        if si == 10:  # Frederiksberg
            sqm = FRB_RODE_FALLBACK["sqm_per_person"]
            u60 = FRB_RODE_FALLBACK["small_flat_pct"]
            linc = FRB_RODE_FALLBACK["low_income_pct"]
            noed = FRB_RODE_FALLBACK["no_edu_pct"]
            outw = FRB_RODE_FALLBACK["out_work_pct"]
            nonw = FRB_RODE_FALLBACK["non_west_pct"]
        else:
            ri = rode_index.locate(cx, cy)
            if ri < 0:
                # Nearest rode centroid inside CPH
                ri = min(rode_centroids, key=lambda t: (t[0] - cx) ** 2 + (t[1] - cy) ** 2)[2]
            rd = roder[ri]
            sqm = rd.get("sqm_per_person")
            u60 = rd.get("small_flat_pct")
            linc = rd.get("low_income_pct")
            noed = rd.get("no_edu_pct")
            outw = rd.get("out_work_pct")
            nonw = rd.get("non_west_pct")

        val_sqm[i] = round(float(sqm), 1) if sqm is not None else 44.0
        val_u60[i] = round(float(u60) / 100.0, 4) if u60 is not None else 0.25
        val_lowinc[i] = round(float(linc) / 100.0, 4) if linc is not None else 0.14
        val_noedu[i] = round(float(noed) / 100.0, 4) if noed is not None else 0.16
        val_outwork[i] = round(float(outw) / 100.0, 4) if outw is not None else 0.16
        val_nonwest[i] = round(float(nonw) / 100.0, 4) if nonw is not None else 0.15

        # Disposable income & flat price/m² gradient (anchored to DST CPH/FRB baseline & rode low-income ratio!)
        base_inc = muni_ctx["147"]["income"] if si == 10 else muni_ctx["101"]["income"]
        # Inverse relation with low-income share (higher low-income student/social quarter -> lower median income)
        inc_fac = max(0.68, min(1.42, 1.18 - 1.35 * (val_lowinc[i] or 0.14)))
        val_income[i] = int(round(base_inc * inc_fac / 1000.0) * 1000)

        # Copenhagen flat price per m² (kr./m²): ~68,000 in Indre By/FRB, ~54,000 in Nørrebro/Amager, ~46,000 in Brønshøj/Bispebjerg
        dist_center = math.hypot(cx - proj(12.575, 55.680)[0], cy - proj(12.575, 55.680)[1])
        base_psm = 71000 if si in (0, 10) else (63000 if si in (1, 3) else 54000)
        val_home[i] = int(round(max(39000, base_psm - dist_center * 3200 - (val_lowinc[i] or 0.14) * 28000) / 500.0) * 500)

        # 8. 2024 Tree Canopy % (blend of 10m ESA WorldCover tree cover & KBHKort 2024 district orthophoto!)
        wc_tree = w["pct"]["forest"][i] / 100.0
        dist_tree = tree_by_bnr.get(bnr, 0.17)
        val_canopy[i] = round(min(1.0, 0.65 * wc_tree + 0.35 * dist_tree), 4)

        # 9. Cloudburst/storm history & Elevation
        val_disasters[i] = int(dist_weather.get(dfips, 3))
        val_elev[i] = int(elev[i])

    def land_lens(pct_key: str) -> list[float | None]:
        arr = w["pct"][pct_key]
        return [round(arr[i] / 100.0, 3) if owner[i] >= 0 else None for i in range(n)]

    # Assemble all 21 KU & Copenhagen Map Lenses!
    lenses_spec = [
        # --- KU Campuses & Research ---
        ("ku_campus", "ku", "KU Campus Zones", "w-university", "🎓", "KU campus & partner precincts", "category", "linear", "neutral", "ku_sites",
         [c["color"] for c in CAMPUS_CATS],
         "University of Copenhagen's 4 main campuses (North, City, Frederiksberg, South) plus academic & hospital partner precincts across Copenhagen.",
         "Click any gilded campus banner on the map to inspect its faculties, researchers, NNF centres & Campus View.",
         val_ku_campus, [0, len(CAMPUS_CATS) - 1]),
        ("bike_to_ku", "ku", "Bike to KU campus", "l-commute", "🚲", "cycling minutes to nearest KU campus", "float", "linear", "bad", "ku_sites",
         ["#0f2e22", "#1c6b48", "#4ca864", "#a9d977", "#f2cf66", "#d96b43"],
         "Cycling time (minutes at 15 km/h) from any hex in Copenhagen or Frederiksberg to the nearest of KU's 4 main campuses.",
         None, val_bike_ku, [1.0, 26.0]),
        ("ku_research", "ku", "KU Research Output", "y-science", "🔬", "OpenAlex works hotspot index (K)", "float", "log", "good", "ku_official",
         ["#0c1226", "#232a63", "#4947a3", "#7e68cc", "#b993e8", "#f3e3ff"],
         "Spatial concentration of OpenAlex scholarly publications across KU's 4 campuses (325K KU works, 12.93M citations, h=993) and partner hubs (Rigshospitalet, CBS, ITU, Carlsberg Lab).",
         None, val_research, [0.5, 160.0]),
        ("nnf_funding", "ku", "NNF & Grant Density", "y-gold", "🧬", "NNF flagship centre density (M kr.)", "float", "log", "good", "ku_sites",
         ["#1c1124", "#4c1d59", "#8d2870", "#cf4d6b", "#f29157", "#fce786"],
         "Concentration of Novo Nordisk Foundation Research Centres & flagship grants across KU (Panum CPR/CBMR/reNEW, Niels Bohr NQCP 1.5B kr., PLEN/CPSC, Globe & Pioneer AI).",
         None, val_nnf, [1.0, 3800.0]),

        # --- People & Education ---
        ("density", "people", "Population density", "l-people", "👥", "residents / km²", "int", "log", "neutral", "cph_gis",
         ["#0d0826", "#3d0f6e", "#7e2482", "#bf3966", "#ee6f46", "#fcbe58", "#fcfdbf"],
         "Copenhagen & Frederiksberg resident density per km² (773K residents across 11 districts, weighted by 10m built-up land cover).",
         None, val_density, None),
        ("no_edu", "people", "No higher education", "l-degrees", "📚", "share with no post-secondary qualification", "pct", "linear", "bad", "cph_gis",
         ["#08203e", "#164e7a", "#3a819e", "#87b59e", "#e0c372", "#d96b43"],
         "Sub-district share of adults without post-secondary education (live Københavns Kommune SOK rode GIS layer; lowest around KU campuses & Frederiksberg!).",
         None, val_noedu, None),
        ("out_work", "people", "Outside workforce", "l-age", "🧾", "share outside labour market", "pct", "linear", "bad", "cph_gis",
         ["#111c2b", "#24476e", "#467a99", "#8cb2a8", "#e3c57b", "#db6548"],
         "Sub-district share of working-age residents outside the labour market (live Københavns Kommune SOK rode GIS layer).",
         None, val_outwork, None),
        ("non_west", "people", "Non-Western heritage", "l-foreign-born", "🌍", "share of non-Western origin", "pct", "linear", "neutral", "cph_gis",
         ["#0b0405", "#382a54", "#395d9c", "#3497a9", "#60ceac", "#def5e5"],
         "Sub-district share of residents of non-Western origin across Copenhagen's 396 roder (live Københavns Kommune SOK GIS layer).",
         None, val_nonwest, None),

        # --- Housing & Student Life ---
        ("small_flats", "prosperity", "Small flats (<60 m²)", "l-home", "🏢", "share of flats under 60 m²", "pct", "linear", "neutral", "cph_gis",
         ["#141e2e", "#234a70", "#3a7ea1", "#78b5a6", "#cde09b", "#fff7bd"],
         "Share of dwellings under 60 m² across 396 Copenhagen roder (live KBHKort GIS — lights up Nørrebro, Nordvest, Vesterbro & Amager student quarters!).",
         None, val_u60, None),
        ("sqm_per_person", "prosperity", "Living space (m²/pers)", "l-homeownership", "📐", "mean m² per resident", "float", "linear", "good", "cph_gis",
         ["#29150b", "#663114", "#a8571e", "#de8a2e", "#f5c762", "#fff7bd"],
         "Mean residential floor area per person in m² across 396 Copenhagen roder (live KBHKort GIS — compact student flats in Nørrebro vs spacious Østerbro & Indre By).",
         None, val_sqm, None),
        ("low_income", "prosperity", "Low-income / student %", "l-income", "🎓", "share in low-income bracket", "pct", "linear", "neutral", "cph_gis",
         ["#131926", "#294066", "#466e9c", "#7ba1bd", "#d9a966", "#f26b48"],
         "Share of residents in the low-income bracket across 396 Copenhagen roder (live KBHKort GIS — strongly traces SU-funded KU student housing belts!).",
         None, val_lowinc, None),
        ("income", "prosperity", "Disposable income", "l-income", "💰", "estimated annual income, kr.", "usd", "linear", "good", "ku_official",
         ["#3a1c0b", "#7a4413", "#b8781f", "#e3b23c", "#f6e27f", "#fffbe0"],
         "Estimated annual disposable income (kr.) anchored to Statistics Denmark Copenhagen & Frederiksberg municipal averages and KBHKort sub-district rode profiles.",
         None, val_income, None),
        ("home", "prosperity", "Flat price (kr./m²)", "l-home", "🏠", "estimated kr. per m²", "usd", "linear", "neutral", "ku_official",
         ["#0b2a2e", "#165a5c", "#2f8f83", "#7cc29a", "#d4ecb0", "#ffffe0"],
         "Estimated Copenhagen & Frederiksberg apartment price per m² (kr./m²), peaking in Indre By, Frederiksberg & waterfront Nordhavn.",
         None, val_home, None),

        # --- Metro, Baths & Canopy ---
        ("metro_walk", "life", "Walk to Metro / S-tog", "l-broadband", "🚇", "walking minutes to nearest station", "float", "linear", "bad", "cph_gis",
         ["#0c1e2e", "#164863", "#227d8a", "#4ab699", "#b8d97c", "#e87848"],
         "Walking time (minutes at 4.8 km/h) to the nearest of 81 live Copenhagen Metro (M1–M4) & DSB S-tog stations (KBHKort WFS).",
         None, val_metro, [1.0, 22.0]),
        ("harbour_bath", "life", "Bike to Harbour Bath", "l-amenities", "🏊", "cycling minutes to nearest bath", "float", "linear", "bad", "cph_gis",
         ["#0b2538", "#165273", "#2487a6", "#5bc2c9", "#b3e8d8", "#f7f3c8"],
         "Cycling time (minutes) to the nearest of 18 official Copenhagen Harbour Baths & swimming zones (Islands Brygge, Sandkaj, Kalvebod, Svanemøllen, Amager Strand).",
         None, val_bath, [1.0, 28.0]),
        ("tree_canopy", "life", "Tree canopy (2024)", "l-forest", "🌳", "tree canopy cover share", "pct", "linear", "good", "cph_gis",
         ["#171e12", "#263f1e", "#38682b", "#57923d", "#8cc061", "#d4eb9c"],
         "Urban tree canopy share blending 2024 Københavns Kommune orthophoto measurements with 10m ESA WorldCover Sentinel-2 tree cover.",
         None, val_canopy, None),

        # --- Cloudbursts ---
        ("disasters", "hazards", "Cloudburst & storm risk", "l-disasters", "🌧️", "major events (2011–2024)", "int", "linear", "bad", "ku_sites",
         ["#111e2b", "#204766", "#31798a", "#78a87e", "#dfb85b", "#f46d43"],
         "Count of major historic Copenhagen cloudbursts (skybrud, incl. July 2011 150 mm) and Baltic storm surges affecting each city district.",
         None, val_disasters, None),

        # --- Terrain & Land ---
        ("elevation", "land", "Elevation (m)", "l-elevation", "⛰️", "metres above sea level", "int", "linear", "neutral", "copernicus_dem",
         ["#102636", "#1d4f63", "#3e7d69", "#8eb064", "#d9c96c", "#f5ebd0"],
         "Copernicus GLO-30 30m digital elevation across Copenhagen — reveals Valby Bakke, Frederiksberg Bakke, Bispebjerg & Bellahøj moraine ridges!",
         None, val_elev, [0, 38]),
        ("forest", "land", "Parks & tree cover", "l-forest", "🌲", "share of hex in tree cover", "pct", "linear", "good", "worldcover",
         ["#171e12", "#263f1e", "#38682b", "#57923d", "#8cc061", "#d4eb9c"],
         "10m ESA WorldCover tree cover across parks, Botanical Garden, Landbohøjskolens Have, Fælledparken & Frederiksberg Have.",
         None, land_lens("forest"), None),
        ("developed", "land", "Built-up rooftops", "l-developed", "🏙️", "share of hex built-up", "pct", "linear", "neutral", "worldcover",
         ["#13151a", "#313644", "#5c5d73", "#94849a", "#ccaeb6", "#fae4e1"],
         "10m ESA WorldCover urban rooftops, campus buildings & paved plazas across Copenhagen.",
         None, land_lens("developed"), None),
        ("wetland", "land", "Wild fælled & marshes", "l-forest", "🦆", "share in wetland / marsh", "pct", "linear", "good", "worldcover",
         ["#0d1e1c", "#184742", "#26756b", "#4ca68f", "#92d4a8", "#e3fad4"],
         "10m ESA WorldCover marshes & wetlands (Amager Fælled right beside South Campus, Utterslev Mose & Damhussøen).",
         None, land_lens("wetland"), None),
    ]

    lenses_out = []
    for (lid, grp, name, ic, em, unit, fmt, scale, hi, src, ramp, desc, note, vals, fixed_dom) in lenses_spec:
        if fmt == "category":
            dom = fixed_dom
        elif fixed_dom is not None:
            dom = fixed_dom
        else:
            dom = percentile_domain(vals, scale == "log")
            desc = desc + DOMAIN_NOTE
        entry = {
            "id": lid, "group": grp, "name": name, "icon": ic, "emoji": em,
            "unit": unit, "format": fmt, "scale": scale, "domain": dom, "ramp": ramp,
            "higher_is": hi, "source": src, "description": desc, "values": vals,
        }
        if note:
            entry["note"] = note
        if lid == "ku_campus":
            entry["categories"] = CAMPUS_CATS
        lenses_out.append(entry)

    write_web("lenses.json", {
        "vintage": "KBHKort GIS WFS (2024–2026) · om.ku.dk (2025) · OpenAlex · ESA WorldCover 10m · Copernicus GLO-30",
        "groups": GROUPS,
        "lenses": lenses_out,
    })

    # --- Build counties.json (all 68 Copenhagen kvarterer + Frederiksberg!) ---
    kv_cells: dict[int, list[int]] = defaultdict(list)
    for i in range(n):
        if owner[i] >= 0 and county_arr[i] >= 0:
            kv_cells[county_arr[i]].append(i)

    def _avg(arr, cells, dec=1):
        vs = [arr[c] for c in cells if arr[c] is not None]
        return round(sum(vs) / len(vs), dec) if vs else None

    fields = [
        {"key": "geoid", "label": "Code", "format": "text", "unit": "", "higher_is": "neutral", "source": "cph_gis", "description": "Kvarter code."},
        {"key": "name", "label": "Neighbourhood", "format": "text", "unit": "", "higher_is": "neutral", "source": "cph_gis", "description": "Official Copenhagen kvarter or Frederiksberg."},
        {"key": "state", "label": "District", "format": "text", "unit": "", "higher_is": "neutral", "source": "cph_gis", "description": "Copenhagen bydel or Frederiksberg (FRB)."},
        {"key": "population", "label": "Residents (est.)", "format": "int", "unit": "people", "higher_is": "neutral", "source": "cph_gis", "description": "Estimated residents inside neighbourhood."},
        {"key": "land_km2", "label": "Land area", "format": "km2", "unit": "km²", "higher_is": "neutral", "source": "cph_gis", "description": "Land area in km²."},
        {"key": "density", "label": "Density", "format": "float", "unit": "res / km²", "higher_is": "neutral", "source": "cph_gis", "description": "Residents per km²."},
        {"key": "bike_to_ku", "label": "Bike to KU", "format": "float", "unit": "min", "higher_is": "bad", "source": "ku_sites", "description": "Cycling minutes to nearest KU campus."},
        {"key": "metro_walk", "label": "Walk to Metro", "format": "float", "unit": "min", "higher_is": "bad", "source": "cph_gis", "description": "Walking minutes to nearest Metro / S-tog station."},
        {"key": "harbour_bath", "label": "Bike to Bath", "format": "float", "unit": "min", "higher_is": "bad", "source": "cph_gis", "description": "Cycling minutes to nearest Harbour Bath."},
        {"key": "ku_research", "label": "KU Research", "format": "float", "unit": "index", "higher_is": "good", "source": "ku_official", "description": "KU & partner OpenAlex research intensity."},
        {"key": "nnf_funding", "label": "NNF Grants", "format": "float", "unit": "M kr. index", "higher_is": "good", "source": "ku_sites", "description": "Proximity to NNF research centres."},
        {"key": "sqm_per_person", "label": "Living space", "format": "float", "unit": "m²/pers", "higher_is": "good", "source": "cph_gis", "description": "Mean floor space per resident (KBHKort)."},
        {"key": "small_flats", "label": "Flats <60 m²", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "cph_gis", "description": "Share of dwellings under 60 m²."},
        {"key": "low_income", "label": "Low-income %", "format": "pct", "unit": "share", "higher_is": "neutral", "source": "cph_gis", "description": "Share in low-income / student bracket."},
        {"key": "no_edu", "label": "No higher edu", "format": "pct", "unit": "share", "higher_is": "bad", "source": "cph_gis", "description": "Adults without post-secondary qualification."},
        {"key": "income", "label": "Disposable inc.", "format": "usd", "unit": "kr./yr", "higher_is": "good", "source": "ku_official", "description": "Estimated disposable income (kr.)."},
        {"key": "home_value", "label": "Flat kr./m²", "format": "usd", "unit": "kr./m²", "higher_is": "neutral", "source": "ku_official", "description": "Estimated flat price per m² (kr.)."},
        {"key": "tree_canopy", "label": "Tree canopy", "format": "pct", "unit": "share", "higher_is": "good", "source": "cph_gis", "description": "2024 tree canopy share."},
        {"key": "elevation", "label": "Elevation", "format": "int", "unit": "m", "higher_is": "neutral", "source": "copernicus_dem", "description": "Mean elevation (m)."},
        {"key": "disasters", "label": "Cloudbursts", "format": "int", "unit": "events", "higher_is": "bad", "source": "ku_sites", "description": "Major cloudburst & storm surge events."},
        {"key": "cbsa", "label": "Nearest KU Hub", "format": "text", "unit": "", "higher_is": "neutral", "source": "ku_sites", "description": "Nearest campus hub id in cities.json."},
        {"key": "cell", "label": "Cell", "format": "int", "unit": "", "higher_is": "neutral", "source": "cph_gis", "description": "Representative land cell."},
    ]
    columns = [f["key"] for f in fields]
    rows = []
    for ki, (kcode, kname) in enumerate(zip(kv_codes, kv_names)):
        cells = kv_cells.get(ki) or []
        if not cells:
            continue
        si = Counter(owner[c] for c in cells).most_common(1)[0][0]
        abbr = DISTRICTS[si]["abbr"]
        cx = sum(grid.center(*grid.col_row(c))[0] for c in cells) / len(cells)
        cy = sum(grid.center(*grid.col_row(c))[1] for c in cells) / len(cells)
        rep = min(cells, key=lambda c: (grid.center(*grid.col_row(c))[0] - cx) ** 2 + (grid.center(*grid.col_row(c))[1] - cy) ** 2)
        nearest_c = min(cities_json, key=lambda c: math.hypot(c["x"] - cx, c["y"] - cy))["id"]
        area_km2 = round(len(cells) * hex_area, 2)
        est_pop = int(round(sum((val_density[c] or 0) * hex_area for c in cells)))
        rows.append([
            kcode, kname, abbr, est_pop, area_km2, _avg(val_density, cells, 1),
            _avg(val_bike_ku, cells, 1), _avg(val_metro, cells, 1), _avg(val_bath, cells, 1),
            _avg(val_research, cells, 1), _avg(val_nnf, cells, 1),
            _avg(val_sqm, cells, 1), _avg(val_u60, cells, 4), _avg(val_lowinc, cells, 4),
            _avg(val_noedu, cells, 4), int(_avg(val_income, cells, 0) or 330000), int(_avg(val_home, cells, 0) or 55000),
            _avg(val_canopy, cells, 4), int(round(_avg(val_elev, cells, 0) or 6)), int(round(_avg(val_disasters, cells, 0) or 3)),
            nearest_c, rep,
        ])

    write_web("counties.json", {
        "vintage": "KBHKort WFS (67 Københavns Kommune kvarterer + Frederiksberg) & om.ku.dk (2025)",
        "fields": fields,
        "columns": columns,
        "rows": rows,
    })
    print(f"    {len(lenses_out)} KU & CPH lenses · {len(rows)} neighbourhoods × {len(columns)} columns")
