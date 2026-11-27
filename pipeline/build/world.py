"""Build web/data/world.json — 80m-radius Albers hex map of Copenhagen, Frederiksberg & KU's 4 Campuses.

Combines:
  - City of Copenhagen 10 bydele + Frederiksberg Kommune (11 urban districts = states)
  - 67 Copenhagen kvarterer + Frederiksberg (68 neighbourhoods = counties)
  - Neighbouring Greater Copenhagen municipalities (Gentofte, Gladsaxe, Rødovre, Hvidovre, Tårnby = owner -2)
  - 10m native ESA WorldCover 2021 Sentinel-2 land cover (parks, trees, urban roofs, wetlands, Øresund & harbour)
  - Exact City of Copenhagen Lakes/Søerne & Frederiksberg Have lake polygons
  - Copernicus GLO-30 30m elevation (Valby Bakke, Frederiksberg Bakke, Bispebjerg, Bellahøj)
"""

from __future__ import annotations

import math
from collections import Counter
import numpy as np

from ..core.geo import AlbersCph, MapProjection, Shape, ShapeIndex
from ..core.hexgrid import HexGrid
from ..core.ku_meta import DISTRICTS, DISTRICT_BY_BYDEL
from ..core.paths import INTERIM
from ..core.store import load_interim, save_interim, write_web

HEX_RADIUS_KM = 0.092  # 92m radius (~184m across!) — street-level campus & park detail framed by Øresund & neighbours!
LON0, LON1 = 12.462, 12.658
LAT0, LAT1 = 55.627, 55.733

WC_TO_COVER = {
    10: 3,   # Tree cover -> forest / urban park canopy
    20: 4,   # Shrubland
    30: 5,   # Grassland / parks (Fælledparken, Amager Fælled, Frederiksberg Have!)
    40: 7,   # Cropland / allotments (kolonihaver)
    50: 9,   # Built-up (urban rooftops)
    60: 2,   # Bare / coastal sand (Amager Strandpark!)
    80: 10,  # Water (Øresund, Copenhagen Harbour, The Lakes)
    90: 8,   # Herbaceous wetland (Utterslev Mose, Amager Fælled marshes)
    95: 8,   # Coastal wetland
}
COVER_TO_PCT_KEY = {3: "forest", 4: "shrub", 5: "grass", 6: "pasture", 7: "crop", 8: "wetland", 9: "developed"}

TABLES = {
    "water": [
        {"id": 0, "name": "Land"},
        {"id": 1, "name": "Øresund Strait", "color": "#1d4563"},
        {"id": 2, "name": "Copenhagen Harbour & Coast", "color": "#286182"},
        {"id": 3, "name": "Lakes (Søerne) & Canals", "color": "#3d85a8"},
    ],
    "relief": [
        {"id": 0, "name": "Flat"},
        {"id": 1, "name": "Moraine Rise (Valby / Frederiksberg Bakke)"},
        {"id": 2, "name": "Hilltop (Bellahøj)"},
        {"id": 3, "name": "Highland"},
    ],
    "cover": [
        {"id": 0, "name": "Water"},
        {"id": 1, "name": "Plains", "color": "#7b8c58"},
        {"id": 2, "name": "Beach & Sand", "color": "#c9ba8e"},
        {"id": 3, "name": "Parks & Tree Canopy", "color": "#3e6e3c"},
        {"id": 4, "name": "Shrub & Heath", "color": "#6d7d4b"},
        {"id": 5, "name": "Park Lawns & Meadows", "color": "#6f964e"},
        {"id": 6, "name": "Green Fields", "color": "#7f9e52"},
        {"id": 7, "name": "Allotment Gardens", "color": "#8ca652"},
        {"id": 8, "name": "Wetlands & Marshes", "color": "#45705c"},
        {"id": 9, "name": "Urban Copenhagen & Campuses", "color": "#7a7772"},
        {"id": 10, "name": "Open Water", "color": "#286182"},
    ],
}

# Subtle historic canals & streams drawn as blue ribbons (Christianshavns Kanal, Frederiksholms Kanal, Ladegårdsåen/Søerne)
CPH_CANALS = [
    ("Christianshavns Kanal", [(12.5872, 55.6695), (12.5902, 55.6725), (12.5948, 55.6754), (12.6002, 55.6788)]),
    ("Frederiksholms Kanal", [(12.5750, 55.6728), (12.5762, 55.6754), (12.5795, 55.6778), (12.5840, 55.6774)]),
    ("Nyhavn Canal", [(12.5872, 55.6806), (12.5906, 55.6798), (12.5945, 55.6790)]),
    ("Frederiksberg Have Canals", [(12.5215, 55.6730), (12.5255, 55.6742), (12.5295, 55.6755), (12.5270, 55.6770)]),
    ("Ørestad Canal (South Campus)", [(12.5892, 55.6650), (12.5898, 55.6615), (12.5882, 55.6565), (12.5865, 55.6495)]),
    ("Sydhavn Sluseholmen Canals", [(12.5480, 55.6500), (12.5515, 55.6475), (12.5555, 55.6462)]),
]


def build() -> None:
    gis = load_interim("cph_gis")
    dem_meta = load_interim("copernicus_dem")
    wc_meta = load_interim("worldcover")

    dem_arr = np.load(INTERIM / dem_meta["npy"])
    wc_arr = np.load(INTERIM / wc_meta["npy"])

    albers = AlbersCph()
    corners = [albers.forward(lo, la) for lo in (LON0, LON1) for la in (LAT0, LAT1)]
    min_x = min(p[0] for p in corners)
    max_x = max(p[0] for p in corners)
    min_y = min(p[1] for p in corners)
    max_y = max(p[1] for p in corners)
    margin = 0.25
    proj = MapProjection(min_x=min_x, max_y=max_y, margin=margin)

    width = (max_x - min_x) + 2 * margin
    height = (max_y - min_y) + 2 * margin
    grid = HexGrid.covering(width, height, HEX_RADIUS_KM)
    n = grid.size

    # Project all spatial indices
    dist_idx_by_nr = {d["bydel_nr"]: i for i, d in enumerate(DISTRICTS)}
    dist_shapes, dist_ids = [], []
    for b in gis["bydele"]:
        si = dist_idx_by_nr.get(b["bydel_nr"])
        if si is not None:
            dist_shapes.append(Shape([[proj(lo, la) for lo, la in r] for r in b["rings"]]))
            dist_ids.append(si)
    dist_index = ShapeIndex(dist_shapes, cell_km=0.4)

    nb_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in nb["rings"]]) for nb in gis["neighbour_munis"]]
    nb_index = ShapeIndex(nb_shapes, cell_km=0.6)

    kv_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in k["rings"]]) for k in gis["kvarterer"]]
    kv_codes = [k["id"] for k in gis["kvarterer"]]
    kv_names = [k["name"] for k in gis["kvarterer"]]
    kv_index = ShapeIndex(kv_shapes, cell_km=0.35)

    lake_shapes = [Shape([[proj(lo, la) for lo, la in r] for r in lk["rings"]]) for lk in gis["lakes"]]
    lake_index = ShapeIndex(lake_shapes, cell_km=0.25)

    # Inverse Albers approx (linearised over 10×10 km Copenhagen box is accurate to < 2 metres!)
    xA, yA = proj(LON0, LAT1)
    xB, yB = proj(LON1, LAT0)
    lon_per_km = (LON1 - LON0) / (xB - xA)
    lat_per_km = (LAT0 - LAT1) / (yB - yA)

    def xy_to_lonlat(x: float, y: float) -> tuple[float, float]:
        return LON0 + (x - xA) * lon_per_km, LAT1 + (y - yA) * lat_per_km

    dh, dw = dem_arr.shape
    wh, ww = wc_arr.shape
    dlon0, dlat_top, ddx, ddy = dem_meta["lon0"], dem_meta["lat_top"], dem_meta["dx"], dem_meta["dy"]
    wlon0, wlat_top, wdx, wdy = wc_meta["lon0"], wc_meta["lat_top"], wc_meta["dx"], wc_meta["dy"]

    owner = [-1] * n
    county = [-1] * n
    water = [0] * n
    relief = [0] * n
    cover = [0] * n
    elev = [0] * n
    pct_arrays = {k: [0] * n for k in ("forest", "crop", "pasture", "grass", "shrub", "wetland", "developed")}

    # Sample 7 points inside each 85m hex (centre + 6 mid-corners) for crisp 10m WorldCover shares!
    R = grid.radius
    sample_offs = [(0.0, 0.0)] + [
        (0.55 * R * math.cos(math.radians(60 * k)), 0.55 * R * math.sin(math.radians(60 * k)))
        for k in range(6)
    ]

    for i in range(n):
        cx, cy = grid.center(*grid.col_row(i))
        lon, lat = xy_to_lonlat(cx, cy)

        # Elevation from Copernicus GLO-30
        dr = int((dlat_top - lat) / ddy)
        dc = int((lon - dlon0) / ddx)
        z = float(dem_arr[dr, dc]) if 0 <= dr < dh and 0 <= dc < dw else 0.0

        # 10m ESA WorldCover multi-point sample inside this 85m hex
        wc_counts: Counter[int] = Counter()
        n_samp = 0
        for ox, oy in sample_offs:
            slo, sla = xy_to_lonlat(cx + ox, cy + oy)
            wr = int((wlat_top - sla) / wdy)
            wc_c = int((slo - wlon0) / wdx)
            if 0 <= wr < wh and 0 <= wc_c < ww:
                v = int(wc_arr[wr, wc_c])
                if v > 0:
                    wc_counts[v] += 1
                    n_samp += 1

        water_frac = wc_counts.get(80, 0) / max(1, n_samp)
        in_lake = lake_index.locate(cx, cy) >= 0

        # District & neighbourhood membership
        di_hit = dist_index.locate(cx, cy)
        si = dist_ids[di_hit] if di_hit >= 0 else -1
        nb_hit = nb_index.locate(cx, cy) if si < 0 else -1

        # Classify land vs water (Lakes / Harbour / Øresund!)
        if in_lake:
            owner[i] = -1
            water[i] = 3  # Freshwater Lakes (Søerne / Frederiksberg canals / Utterslev Mose)
            cover[i] = 10
            elev[i] = 0
            continue

        if water_frac >= 0.57 or (si < 0 and nb_hit < 0):
            owner[i] = -1
            # Harbour / near-shore vs deeper Øresund
            if si >= 0 or (lon < 12.615 and lat < 55.712):
                water[i] = 2  # Copenhagen Harbour & coastal waters
                elev[i] = -5
            else:
                water[i] = 1  # Øresund Strait
                elev[i] = -12
            cover[i] = 10
            continue

        # Owned land (Copenhagen/Frederiksberg) or neighbour municipality (-2)
        if si >= 0:
            owner[i] = si
            ki = kv_index.locate(cx, cy)
            county[i] = ki if ki >= 0 else -1
        else:
            owner[i] = -2

        elev[i] = int(round(max(0.0, z)))
        # Relief: gentle moraine rises at Valby Bakke (25-31m), Frederiksberg Bakke, Bispebjerg & Bellahøj (30-42m)
        if elev[i] >= 32:
            relief[i] = 2
        elif elev[i] >= 18:
            relief[i] = 1
        else:
            relief[i] = 0

        # Continuous land cover % (excluding water pixels)
        land_n = sum(cnt for k, cnt in wc_counts.items() if k != 80)
        cov_counts: Counter[int] = Counter()
        for k, cnt in wc_counts.items():
            if k == 80:
                continue
            cid = WC_TO_COVER.get(k, 9)
            cov_counts[cid] += cnt
        if land_n > 0:
            dom = cov_counts.most_common(1)[0][0]
            cover[i] = dom
            for cid, cnt in cov_counts.items():
                pk = COVER_TO_PCT_KEY.get(cid)
                if pk:
                    pct_arrays[pk][i] = min(100, int(round(100.0 * cnt / land_n)))
        else:
            cover[i] = 9
            pct_arrays["developed"][i] = 100

    # Fill any orphan owned hex without a kvarter id from nearest owned neighbour
    for i in range(n):
        if owner[i] >= 0 and county[i] < 0:
            for nb in grid.neighbours(i):
                if owner[nb] == owner[i] and county[nb] >= 0:
                    county[i] = county[nb]
                    break
            if county[i] < 0:
                # Fallback to Frederiksberg (last index) if owner is 10, else first kvarter
                county[i] = len(kv_codes) - 1 if owner[i] == 10 else 0

    # Project canals as river polylines
    rivers = []
    for rname, pts in CPH_CANALS:
        ppts = [[round(proj(lo, la)[0], 2), round(proj(lo, la)[1], 2)] for lo, la in pts]
        rivers.append({"name": rname, "tier": 2, "pts": ppts})

    # District (state) records for world.json
    states_world = [{"fips": d["fips"], "abbr": d["abbr"], "name": d["name"]} for d in DISTRICTS]
    counties_world = [{"geoid": kv_codes[k], "name": kv_names[k]} for k in range(len(kv_codes))]

    world_doc = {
        "version": 2,
        "projection": proj.to_dict(),
        "width": round(width, 2),
        "height": round(height, 2),
        "margin": margin,
        "grid": {"radius": grid.radius, "cols": grid.cols, "rows": grid.rows},
        "tables": TABLES,
        "states": states_world,
        "counties": counties_world,
        "owner": owner,
        "county": county,
        "water": water,
        "relief": relief,
        "cover": cover,
        "elev": elev,
        "pct": pct_arrays,
        "rivers": rivers,
    }
    write_web("world.json", world_doc)

    # Save interim world for downstream builders
    save_interim("_world", {
        "grid": {"radius": grid.radius, "cols": grid.cols, "rows": grid.rows},
        "projection": proj.to_dict(),
        "width": width,
        "height": height,
        "states": [d["fips"] for d in DISTRICTS],
        "kv_codes": kv_codes,
        "kv_names": kv_names,
        "owner": owner,
        "county": county,
        "water": water,
        "cover": cover,
        "elev": elev,
        "pct": pct_arrays,
    })

    cph_n = sum(1 for o in owner if o >= 0)
    lake_n = sum(1 for wt in water if wt == 3)
    for_n = sum(1 for o in owner if o == -2)
    print(f"    Map {width:.1f}×{height:.1f} km → {grid.cols}×{grid.rows} = {n:,} hexes (R={grid.radius*1000:.0f}m)")
    print(f"    CPH+FRB land: {cph_n:,} hexes · Lakes/Søerne: {lake_n} · Neighbour munis: {for_n:,} · Canals: {len(rivers)}")
    print(f"    Cover mix: {dict(Counter(cover[i] for i in range(n) if owner[i] >= 0))}")
