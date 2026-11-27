"""Build kuciv's 5 optional map-layer & advisor files:
  - infrastructure.json (Copenhagen Cycle Superhighways & boulevards, Metro M1–M4 + S-tog, Harbour Bus piers, Rail hubs)
  - trade.json          (Inter-campus bike & Metro corridors connecting KU's 4 Campuses + partner hubs)
  - military.json       (Historic Copenhagen fortifications & Royal Danish Defence sites: Kastellet, Holmen, Frederiksberg Slot)
  - wonders.json        (33 KU & Copenhagen Wonders: 10 KU buildings, 6 NNF centres, 8 landmarks/museums, 6 parks, 3 harbour baths)
  - disasters.json      (Historic Copenhagen cloudbursts & Baltic storm surges 2011–2024)
"""

from __future__ import annotations

import heapq
import json
import math
from collections import Counter, defaultdict

from ..core.geo import MapProjection, nearest_land
from ..core.hexgrid import HexGrid
from ..core.ku_meta import CAMPUS_HUBS, DISTRICTS, DISTRICT_BY_FIPS
from ..core.paths import WEB_DATA
from ..core.store import load_interim, write_web

# Key Copenhagen Cycle Superhighways & Inter-Campus Boulevards (connecting all 4 KU Campuses!)
CPH_CYCLE_CORRIDORS = [
    ("Dronning Louises Bro & Nørrebrogade (C99)", 0, [
        (12.5716, 55.6833), (12.5635, 55.6868), (12.5558, 55.6915), (12.5485, 55.6958), (12.5382, 55.7004),
    ]),
    ("Tagensvej & Nørre Allé (North Campus Spine)", 0, [
        (12.5635, 55.6868), (12.5642, 55.6936), (12.5612, 55.7012), (12.5538, 55.7037), (12.5416, 55.7095), (12.5360, 55.7165),
    ]),
    ("Jagtvej & Østerbrogade (Science Ring)", 0, [
        (12.5400, 55.6910), (12.5520, 55.6952), (12.5612, 55.7012), (12.5715, 55.7048), (12.5774, 55.7064), (12.5778, 55.7155),
    ]),
    ("Åboulevard & Rosenørns Allé (City ↔ Frederiksberg)", 0, [
        (12.5716, 55.6833), (12.5610, 55.6824), (12.5535, 55.6820), (12.5430, 55.6808), (12.5326, 55.6812), (12.5198, 55.6838),
    ]),
    ("Frederiksberg Allé & Vesterbrogade (C95)", 0, [
        (12.5648, 55.6728), (12.5530, 55.6720), (12.5425, 55.6736), (12.5320, 55.6744), (12.5180, 55.6720), (12.5020, 55.6705),
    ]),
    ("Amager Boulevard & Njalsgade (City ↔ South Campus KUA)", 0, [
        (12.5724, 55.6798), (12.5785, 55.6740), (12.5835, 55.6685), (12.5902, 55.6626), (12.5960, 55.6575), (12.6050, 55.6515),
    ]),
    ("Green Path / Den Grønne Sti (Frederiksberg ↔ Nørrebro)", 0, [
        (12.5198, 55.6838), (12.5326, 55.6812), (12.5413, 55.6819), (12.5442, 55.6895), (12.5465, 55.6960), (12.5538, 55.7037),
    ]),
    ("H.C. Andersens Boulevard & Langebro", 0, [
        (12.5716, 55.6833), (12.5685, 55.6761), (12.5735, 55.6710), (12.5790, 55.6672), (12.5858, 55.6636),
    ]),
    ("Harbour Circle & Cykelslangen (Havneringen)", 1, [
        (12.5965, 55.7082), (12.5960, 55.6965), (12.5935, 55.6850), (12.5865, 55.6775), (12.5824, 55.6736),
        (12.5765, 55.6685), (12.5665, 55.6635), (12.5580, 55.6575), (12.5540, 55.6495),
    ]),
    ("Sølvgade & Øster Voldgade (CSS ↔ Botanical ↔ Østerport)", 1, [
        (12.5716, 55.6833), (12.5736, 55.6871), (12.5785, 55.6890), (12.5877, 55.6925), (12.5860, 55.7010),
    ]),
    ("Blegdamsvej (Panum ↔ Rigshospitalet ↔ NBI ↔ Trianglen)", 1, [
        (12.5625, 55.6912), (12.5642, 55.6936), (12.5685, 55.6958), (12.5724, 55.6975), (12.5775, 55.6993),
    ]),
    ("Amagerbrogade & Torvegade (Christianshavn ↔ Amager)", 1, [
        (12.5861, 55.6805), (12.5912, 55.6723), (12.5975, 55.6660), (12.6050, 55.6600), (12.6130, 55.6525),
    ]),
    ("Søndre Fasanvej & Valby Langgade (Frederiksberg ↔ Valby)", 1, [
        (12.5250, 55.6860), (12.5250, 55.6780), (12.5255, 55.6710), (12.5220, 55.6645), (12.5050, 55.6640),
    ]),
]

# Copenhagen Harbour Bus Piers & Ferry Terminals (ports.json layer)
HARBOUR_PIERS = [
    {"id": "hb-diamond", "name": "Det Kgl. Bibliotek (Black Diamond Pier 991/992)", "type": "Harbour Bus", "district": "01", "lon": 12.5826, "lat": 55.6733, "pax": 245000},
    {"id": "hb-nyhavn", "name": "Nyhavn & Inderhavnsbroen Pier", "type": "Harbour Bus", "district": "01", "lon": 12.5948, "lat": 55.6786, "pax": 310000},
    {"id": "hb-refshale", "name": "Refshaleøen & Opera Pier", "type": "Harbour Bus", "district": "01", "lon": 12.6080, "lat": 55.6910, "pax": 220000},
    {"id": "hb-orientkaj", "name": "Orientkaj & Nordhavn Cruise Quay", "type": "Harbour & Cruise", "district": "02", "lon": 12.6020, "lat": 55.7095, "pax": 185000},
    {"id": "hb-brygge", "name": "Islands Brygge & Teglholmen Pier", "type": "Harbour Bus", "district": "10", "lon": 12.5768, "lat": 55.6678, "pax": 195000},
]

# Major Rail & Metro Interchanges serving KU (mapped cleanly into the transit hub slot)
RAIL_HUBS = [
    {"id": "NRP", "name": "Nørreport Station (City Campus Gateway · M1/M2/S-tog)", "city": "Indre By (City Campus)", "hub": "L", "district": "01", "lon": 12.5716, "lat": 55.6833, "pax": 250000},
    {"id": "CPH-H", "name": "København H (Central Station · M3/M4/S-tog/Regional)", "city": "Vesterbro / City", "hub": "L", "district": "04", "lon": 12.5648, "lat": 55.6728, "pax": 225000},
    {"id": "FRB", "name": "Frederiksberg Station (Frederiksberg Campus · M1/M2/M3)", "city": "Frederiksberg", "hub": "M", "district": "11", "lon": 12.5326, "lat": 55.6812, "pax": 74000},
    {"id": "IBR", "name": "Islands Brygge Station (South Campus KUA · M1)", "city": "Amager Vest (KUA)", "hub": "M", "district": "10", "lon": 12.5858, "lat": 55.6636, "pax": 42000},
    {"id": "VHR", "name": "Vibenshus Runddel (North Campus NBI/HCØ · M3)", "city": "Østerbro (North Campus)", "hub": "M", "district": "02", "lon": 12.5641, "lat": 55.7064, "pax": 36000},
    {"id": "OST", "name": "Østerport Station (M3/M4/S-tog/Øresund)", "city": "Østerbro / Indre By", "hub": "M", "district": "02", "lon": 12.5877, "lat": 55.6925, "pax": 88000},
]

# Historic Copenhagen Fortifications & Royal Danish Defence Institutions
CPH_FORTS = [
    {"id": "dk-kastellet", "name": "Kastellet (1664 Star Fortress & Chief of Defence HQ)", "component": "army", "joint": True, "tier": "major", "district": "01", "lon": 12.5944, "lat": 55.6914, "area_km2": 0.25, "is_range": False},
    {"id": "dk-holmen", "name": "Flådestation Holmen / Nyholm (Royal Danish Navy 1690)", "component": "navy", "joint": False, "tier": "major", "district": "01", "lon": 12.6052, "lat": 55.6852, "area_km2": 0.42, "is_range": False},
    {"id": "dk-frb-slot", "name": "Frederiksberg Slot (Royal Danish Military Academy)", "component": "army", "joint": False, "tier": "major", "district": "11", "lon": 12.5248, "lat": 55.6716, "area_km2": 0.18, "is_range": False},
    {"id": "dk-rosenborg", "name": "Livgardens Kaserne (Royal Life Guards at Rosenborg)", "component": "army", "joint": False, "tier": "base", "district": "01", "lon": 12.5782, "lat": 55.6860, "area_km2": 0.08, "is_range": False},
    {"id": "dk-svanemolle", "name": "Svanemøllens Kaserne (Royal Danish Defence College)", "component": "other", "joint": True, "tier": "base", "district": "02", "lon": 12.5688, "lat": 55.7165, "area_km2": 0.22, "is_range": False},
    {"id": "dk-trekroner", "name": "Trekroner Søfort (1787 Harbour Sea Fortress)", "component": "navy", "joint": False, "tier": "base", "district": "02", "lon": 12.6122, "lat": 55.7028, "area_km2": 0.05, "is_range": False},
]


def _hex_walk(grid: HexGrid, c0: int, c1: int) -> list[int]:
    if c0 == c1 or c0 < 0 or c1 < 0:
        return [c0] if c0 >= 0 else []
    tx, ty = grid.center(*grid.col_row(c1))
    path = [c0]
    cur = c0
    for _ in range(45):
        if cur == c1:
            break
        nbs = grid.neighbours(cur)
        nxt = min(nbs, key=lambda j: math.hypot(grid.center(*grid.col_row(j))[0] - tx, grid.center(*grid.col_row(j))[1] - ty))
        if nxt == cur or nxt in path:
            break
        path.append(nxt)
        cur = nxt
    return path


def _rasterize_line(grid: HexGrid, owner: list[int], proj: MapProjection, line: list[tuple[float, float]]) -> list[tuple[int, int]]:
    pts = [proj(lo, la) for lo, la in line]
    cells: list[int] = []
    for a, b in zip(pts, pts[1:]):
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        steps = max(1, int(math.ceil(dist / 0.05)))
        for k in range(steps + 1):
            t = k / steps
            c = grid.cell_at(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            if c < 0 or owner[c] == -2:
                continue
            if not cells or cells[-1] != c:
                cells.append(c)

    chain: list[int] = []
    for c in cells:
        if not chain:
            chain.append(c)
        elif c in grid.neighbours(chain[-1]):
            chain.append(c)
        else:
            chain.extend(_hex_walk(grid, chain[-1], c)[1:])

    cleaned = []
    for c in chain:
        if len(cleaned) >= 2 and c in grid.neighbours(cleaned[-2]):
            cleaned[-1] = c
        elif not cleaned or cleaned[-1] != c:
            cleaned.append(c)

    pairs = []
    for a, b in zip(cleaned, cleaned[1:]):
        if a == b or b not in grid.neighbours(a) or owner[a] == -2 or owner[b] == -2:
            continue
        pairs.append((min(a, b), max(a, b)))
    return pairs


def build() -> None:
    w = load_interim("_world")
    sites = load_interim("ku_sites")
    cities_json = json.loads((WEB_DATA / "cities.json").read_text(encoding="utf-8"))
    states_json = json.loads((WEB_DATA / "states.json").read_text(encoding="utf-8"))

    grid = HexGrid(**w["grid"])
    proj = MapProjection(**w["projection"])
    owner = w["owner"]
    county_arr = w["county"]
    kv_codes = w["kv_codes"]
    reg_idx_by_fips = {f: i for i, f in enumerate(w["states"])}
    state_by_abbr = {s["abbr"]: s for s in states_json}
    city_by_id = {c["id"]: c for c in cities_json}

    # --- 1. infrastructure.json (Cycle Superhighways, Metro M1–M4 + S-tog, Harbour Bus, Rail Hubs) ---
    road_links: dict[tuple[int, int], tuple[int, str | None]] = {}
    for rname, cls, ln in CPH_CYCLE_CORRIDORS:
        for pair in _rasterize_line(grid, owner, proj, ln):
            prev = road_links.get(pair)
            if prev is None or cls < prev[0]:
                road_links[pair] = (cls, rname)

    rail_links: dict[tuple[int, int], int] = {}
    for _, _, ln in sites["metro"]:
        for pair in _rasterize_line(grid, owner, proj, ln):
            rail_links[pair] = 0
    for _, _, ln in sites["stog"]:
        for pair in _rasterize_line(grid, owner, proj, ln):
            if pair not in rail_links:
                rail_links[pair] = 1

    ports_out = []
    for rk, p in enumerate(HARBOUR_PIERS, 1):
        x, y = proj(p["lon"], p["lat"])
        dfips = p["district"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips])
        kv = kv_codes[county_arr[cell]] if 0 <= county_arr[cell] < len(kv_codes) else kv_codes[0]
        ports_out.append({
            "id": p["id"], "name": p["name"], "type": p["type"], "rank": rk,
            "tons": p["pax"], "domestic": None, "foreign": None, "imports": None, "exports": None,
            "year": 2025, "x": round(x, 2), "y": round(y, 2), "cell": cell,
            "county": kv, "cbsa": "ku-city", "state": DISTRICT_BY_FIPS[dfips]["abbr"],
        })

    airports_out = []
    for a in RAIL_HUBS:
        x, y = proj(a["lon"], a["lat"])
        dfips = a["district"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips])
        kv = kv_codes[county_arr[cell]] if 0 <= county_arr[cell] < len(kv_codes) else kv_codes[0]
        airports_out.append({
            "id": a["id"], "name": a["name"], "city": a["city"], "hub": a["hub"],
            "enplanements": a["pax"] * 365, "enplanements_prev": int(a["pax"] * 355),
            "cargo_lbs": 0, "cargo_tonnes": 0, "year": 2025,
            "x": round(x, 2), "y": round(y, 2), "cell": cell,
            "county": kv, "cbsa": "ku-city", "state": DISTRICT_BY_FIPS[dfips]["abbr"],
        })

    write_web("infrastructure.json", {
        "version": 1,
        "vintage": {
            "roads": "Copenhagen Cycle Superhighways (Supercykelstier) & Green Bike Paths (2025)",
            "rail": "Copenhagen Metro (M1, M2, M3 Cityringen, M4) & DSB S-tog (2025)",
            "ports": "Movia Electric Harbour Bus (991/992) & Waterfront Piers (2025)",
            "airports": "Major Metro & S-tog Campus Gateways (Nørreport, København H, Frederiksberg, Islands Brygge)",
        },
        "sources": ["cph_gis", "ku_sites"],
        "rules": {
            "roads": "Copenhagen's primary Cycle Superhighways, Green Paths (Den Grønne Sti) & Harbour Circle linking all 4 KU campuses.",
            "rail": "24/7 driverless Copenhagen Metro lines M1–M4 (main) and DSB S-tog Boulevardbanen & Ringbanen F (secondary).",
            "ports": "Electric Harbour Bus piers connecting Black Diamond, Nyhavn, Refshaleøen, Nordhavn & Islands Brygge.",
            "airports": "Key rail & Metro interchange gateways serving University of Copenhagen students and staff.",
        },
        "road_classes": [{"id": "interstate", "name": "Cycle Superhighway / Campus Spine"}, {"id": "major", "name": "Green Path & Harbour Circle"}],
        "rail_tiers": [{"id": "main", "name": "Copenhagen Metro (M1–M4)"}, {"id": "secondary", "name": "DSB S-tog Rail"}],
        "hubs": {"L": "Primary Metro/S-tog Hub", "M": "Campus Metro Station", "S": "Local Station", "N": "Stop"},
        "roads": [[a, b, cls, nm] for (a, b), (cls, nm) in sorted(road_links.items())],
        "rail": [[a, b, t] for (a, b), t in sorted(rail_links.items())],
        "ports": ports_out,
        "airports": airports_out,
    })

    # --- 2. trade.json (Inter-Campus Bike & Metro Academic Corridors!) ---
    adj: dict[int, list[tuple[int, float]]] = defaultdict(list)
    road_cost = {pair: (1.0 if cls == 0 else 1.35) for pair, (cls, _) in road_links.items()}
    rail_set = set(rail_links)
    for i in range(grid.size):
        if owner[i] == -2:
            continue
        for j in grid.neighbours(i):
            if owner[j] == -2:
                continue
            pair = (min(i, j), max(i, j))
            if pair in rail_set:
                cost = 0.85
            elif pair in road_cost:
                cost = road_cost[pair]
            elif owner[i] >= 0 and owner[j] >= 0:
                cost = 2.8
            else:
                cost = 9.0
            adj[i].append((j, cost))

    def shortest_path(src: int, dst: int) -> list[int]:
        if src == dst:
            return [src]
        pq = [(0.0, src)]
        dist = {src: 0.0}
        prev = {src: -1}
        while pq:
            d, u = heapq.heappop(pq)
            if u == dst:
                break
            if d > dist.get(u, 1e18):
                continue
            for v, cost in adj[u]:
                nd = d + cost
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        if dst not in prev:
            return [src, dst]
        path, cur = [], dst
        while cur >= 0:
            path.append(cur)
            cur = prev[cur]
        return path[::-1]

    zone_defs = [
        ("city", "ku-city", "City Campus (Frue Plads & CSS)", "City Campus", "IND"),
        ("north", "ku-north", "North Campus (Panum, NBI & HCØ)", "North Campus", "OST"),
        ("frederiksberg", "ku-frederiksberg", "Frederiksberg Campus (PLEN/CPSC/Vet)", "Frederiksberg", "FRB"),
        ("south", "ku-south", "South Campus (KUA — HUM/JUR/TEOL)", "South Campus", "AMV"),
        ("partner_cbs", "cph-cbs", "CBS Frederiksberg (Partner)", "CBS", "FRB"),
        ("partner_itu", "cph-itu", "ITU Ørestad (Partner)", "ITU", "AMV"),
    ]
    zones = []
    zone_anchor = {}
    for zid, cid, zname, zshort, abbr in zone_defs:
        c = city_by_id[cid]
        anchor = {"cell": c["cell"], "x": c["x"], "y": c["y"], "city": cid}
        zone_anchor[zid] = anchor
        zones.append({
            "id": zid, "faf": [zid], "name": zname, "short": zshort,
            "kind": "metro", "states": [abbr], "cities": [cid], "counties": 1,
            "anchor": anchor, "partners": [],
            "totals_musd": {"within": round(c["gdp"] / 1e6, 1), "other_zones": 0.0, "import": 0.0, "export": 0.0},
        })
    zone_by_id = {z["id"]: z for z in zones}

    campus_corridors = [
        ("city", "north", 6800, 2.4, "bike_metro", "SCIENCE/SUND lectures, labs & library runs"),
        ("city", "south", 5900, 2.3, "metro", "M1 Nørreport ↔ Islands Brygge (HUM/JUR/SAMF)"),
        ("city", "frederiksberg", 4200, 2.2, "bike_metro", "M1/M2 & Rosenørns Allé bike spine (PLEN/FOOD/Vet)"),
        ("north", "frederiksberg", 3900, 2.7, "bike", "Den Grønne Sti: SCIENCE/SUND collaborations (PLEN ↔ Biocenter/Panum)"),
        ("north", "south", 2600, 4.4, "metro", "M3+M1 & Harbour Circle cross-town students"),
        ("frederiksberg", "south", 1800, 4.1, "metro", "M1 direct Frederiksberg ↔ Islands Brygge"),
        ("frederiksberg", "partner_cbs", 2900, 0.9, "bike", "Frederiksberg neighbour collaborations (KU ↔ CBS)"),
        ("south", "partner_itu", 2100, 0.5, "bike", "Ørestad Nord neighbour link (KUA ↔ ITU)"),
    ]
    routes_out = []
    partner_lists: dict[str, list] = defaultdict(list)
    for rk, (a, b, daily_trips, dist_km, mode, comm) in enumerate(campus_corridors, 1):
        val_m = round(daily_trips * 0.12, 1)  # Academic interaction index (M DKK equivalent activity)
        mode_k = "rail" if "metro" in mode else "truck"
        routes_out.append({
            "rank": rk, "a": a, "b": b, "value_musd": val_m,
            "tons_k": round(daily_trips / 1000.0, 1),
            "tmiles_m": round(daily_trips * dist_km / 1000.0, 2),
            "modes": {"rail": 0.45 if "metro" in mode else 0.15, "truck": 0.55 if "metro" in mode else 0.85, "water": 0.0, "air": 0.0, "multiple": 0.0, "pipeline": 0.0, "other": 0.0},
            "top_mode": mode_k, "top_commodity": "campus_trips", "dist_km": dist_km,
            "detail": comm,
            "path": shortest_path(zone_anchor[a]["cell"], zone_anchor[b]["cell"]),
        })
        partner_lists[a].append([b, val_m, mode_k])
        partner_lists[b].append([a, val_m, mode_k])
        zone_by_id[a]["totals_musd"]["other_zones"] = round(zone_by_id[a]["totals_musd"]["other_zones"] + val_m, 1)
        zone_by_id[b]["totals_musd"]["other_zones"] = round(zone_by_id[b]["totals_musd"]["other_zones"] + val_m, 1)

    for z in zones:
        z["partners"] = sorted(partner_lists[z["id"]], key=lambda x: -x[1])[:4]

    write_web("trade.json", {
        "version": 1,
        "vintage": "University of Copenhagen Inter-Campus Mobility (Metro M1–M4 & Cycle Superhighways, 2025)",
        "year": 2025,
        "sources": ["ku_official", "ku_sites", "cph_gis"],
        "rule": "Daily student & researcher inter-campus flows linking KU's 4 main campuses and neighbouring universities along Copenhagen's Cycle Superhighways and Metro.",
        "path_note": "Corridors follow shortest paths over the Metro M1–M4, S-tog and Cycle Superhighway hex grid.",
        "units": {"value_musd": "M kr. academic corridor flow", "tons_k": "thousand daily campus trips", "tmiles_m": "thousand bike/Metro km / day"},
        "modes": [
            {"id": "truck", "name": "Bicycle (Cycle Superhighways)"},
            {"id": "rail", "name": "Metro & S-tog"},
            {"id": "water", "name": "Electric Harbour Bus"},
            {"id": "air", "name": "International Exchange"},
            {"id": "multiple", "name": "Bike + Metro"},
            {"id": "pipeline", "name": "Data / Fiber"},
            {"id": "other", "name": "Walking"},
        ],
        "commodities": {"campus_trips": "Daily KU students, PhDs & staff crossing town"},
        "national_musd": {"domestic": 11564.0, "import": 658.0, "export": 4189.0},
        "zones": zones,
        "routes": routes_out,
    })

    # --- 3. military.json (Historic Copenhagen Fortifications & Royal Danish Defence Institutions) ---
    insts_out = []
    city_mil: dict[str, dict] = {}
    for b in CPH_FORTS:
        x, y = proj(b["lon"], b["lat"])
        dfips = b["district"]
        abbr = DISTRICT_BY_FIPS[dfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips])
        kv = kv_codes[county_arr[cell]] if 0 <= county_arr[cell] < len(kv_codes) else kv_codes[0]
        cid = "ku-frederiksberg" if dfips == "11" else "ku-city"
        insts_out.append({
            "id": b["id"], "name": b["name"], "component": b["component"], "joint": b["joint"],
            "status": "act", "tier": b["tier"], "curated": b["tier"] == "major",
            "area_km2": b["area_km2"], "cells": None, "x": round(x, 2), "y": round(y, 2), "cell": cell,
            "county": kv, "cbsa": cid, "state": abbr, "state_filed": abbr,
        })
        city_mil.setdefault(cid, {"tier": "garrison", "armed_forces": 900, "share": 0.04, "naval": b["component"] == "navy", "installations": [], "installation_count": 0})
        city_mil[cid]["installations"].append(b["id"])
        city_mil[cid]["installation_count"] += 1

    mil_states = {}
    for d in DISTRICTS:
        abbr = d["abbr"]
        n_b = sum(1 for b in insts_out if b["state"] == abbr)
        act = 1100 if abbr == "IND" else (450 if abbr in ("FRB", "OST") else 80)
        grd = 350 if abbr in ("IND", "FRB", "OST") else 120
        civ = 220 if abbr == "IND" else 60
        spend = act * 850000
        mil_states[abbr] = {
            "personnel": {
                "active": {"army": round(act * 0.6), "navy": round(act * 0.3), "marines": 0, "air_force": round(act * 0.1), "space_force": 0, "coast_guard": 0, "total": act},
                "guard_reserve": {"army_guard": grd, "army_reserve": 0, "navy_reserve": 0, "marine_reserve": 0, "air_guard": 0, "air_force_reserve": 0, "coast_guard_reserve": 0, "total": grd},
                "civilian": {"army": round(civ * 0.5), "navy": round(civ * 0.3), "marines": 0, "air_force": 0, "defense_wide": civ - round(civ * 0.8), "total": civ},
                "total": act + grd + civ,
            },
            "spending": {
                "total": spend, "contracts": round(spend * 0.45), "grants": round(spend * 0.05), "payroll": round(spend * 0.50),
                "payroll_parts": {"civilian": round(spend * 0.15), "active_duty": round(spend * 0.25), "guard_reserve": round(spend * 0.10)},
                "pct_gdp": 0.015, "per_resident": round(spend / max(1, d["pop_2025"])), "personnel": act + civ,
                "top_counties": [], "top_vendors": [],
            },
        }

    write_web("military.json", {
        "version": 1,
        "vintage": {"installations": "Forsvaret Copenhagen Historic & Command Sites (2025)", "personnel": "Danish Defence Command", "spending": "Copenhagen garrison & academy estimates (DKK)", "acs": "2025"},
        "sources": ["ku_sites"],
        "rule": "Historic royal fortifications, naval stations & military academies embedded inside Copenhagen (Kastellet 1664, Holmen 1690, Frederiksberg Slot & Rosenborg).",
        "rules": {
            "tier": "Major = Kastellet Citadel, Holmen Naval Station & Royal Military Academy; Base = Rosenborg Life Guards, Svanemøllen Defence College & Trekroner Sea Fort.",
            "ranges": "No live-firing ranges inside urban Copenhagen.",
            "encampment": "Districts hosting historic Copenhagen military academies or naval stations.",
            "installations": "Active Defence Command, Naval & Officer Academy sites in Copenhagen.",
        },
        "flagships": ["Kastellet (1664 Star Fortress)", "Holmen Naval Station", "Frederiksberg Slot (Military Academy)", "Rosenborg Life Guards", "Royal Danish Defence College"],
        "caveats": "Urban Copenhagen hosts command HQ, officer academies, ceremonial Royal Life Guards & historic naval heritage rather than heavy combat brigades.",
        "components": [
            {"id": "army", "name": "Royal Danish Army & Life Guards", "codes": ["dk-army"]},
            {"id": "navy", "name": "Royal Danish Navy (Søværnet)", "codes": ["dk-navy"]},
            {"id": "other", "name": "Defence Command & Academy", "codes": ["dk-joint"]},
        ],
        "installations": insts_out,
        "ranges": [],
        "states": mil_states,
        "national": {
            "personnel": {
                "active": {"army": 1650, "navy": 720, "marines": 0, "air_force": 210, "space_force": 0, "coast_guard": 0, "total": 2580},
                "guard_reserve": {"army_guard": 1800, "total": 1800},
                "civilian": {"total": 780},
                "total": 5160,
            },
            "personnel_scope": "Copenhagen-stationed Defence HQ, Officer Academies, Royal Life Guards & Home Guard",
            "spending": {"total": 2190000000, "contracts": 985000000, "grants": 110000000, "payroll": 1095000000, "pct_gdp": 0.015, "per_resident": 2830, "scope": "Copenhagen garrison & academy estimates (DKK)"},
            "veterans": 8200,
            "armed_forces_resident": 2580,
            "acs_scope": "Copenhagen & Frederiksberg",
        },
        "cities": city_mil,
    })

    # --- 4. wonders.json (33 KU & Copenhagen Wonders: KU Buildings, NNF Centres, Landmarks, Parks, Harbour Baths) ---
    wonders_list = []
    baths_out = []
    nnf_out = []
    for rk, it in enumerate(sites["wonders"], 1):
        x, y = proj(it["lon"], it["lat"])
        dfips = it["district"]
        abbr = DISTRICT_BY_FIPS[dfips]["abbr"]
        cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips]) if it["kind"] != "harbour_bath" else grid.cell_at(x, y)
        if cell < 0:
            cell = nearest_land(grid, owner, x, y, reg_idx_by_fips[dfips])
        kv = kv_codes[county_arr[cell]] if 0 <= county_arr[cell] < len(kv_codes) else kv_codes[0]

        cells = None
        if it.get("radius_km"):
            rad = it["radius_km"]
            cells = sorted({
                i for i in range(grid.size)
                if owner[i] >= 0 and math.hypot(grid.center(*grid.col_row(i))[0] - x, grid.center(*grid.col_row(i))[1] - y) <= rad
            } | {cell})

        metrics = {"detail": it["detail"]}
        if it["kind"] == "university":
            metrics.update({"rd_usd": int(it.get("rd_mdkk", 500) * 1e6), "year": int(it.get("year", 2025)), "r1": True, "med_school": "Panum" in it["name"] or "Mærsk" in it["name"]})
        elif it["kind"] == "nnf_center":
            metrics.update({"grant_dkk": int(it.get("grant_mdkk", 500) * 1e6), "grant_mdkk": it.get("grant_mdkk", 500)})
            nnf_out.append({"id": it["id"], "name": it["name"], "short": it["short"], "grant_mdkk": it.get("grant_mdkk", 0), "detail": it["detail"], "x": round(x, 2), "y": round(y, 2), "cell": cell, "state": abbr})
        elif it["kind"] == "landmark":
            metrics.update({"designated": it.get("designated", "")})
        elif it["kind"] in ("natural", "harbour_bath"):
            metrics.update({"visits": it.get("visits", 300000), "visits_year": 2024})
            if it["kind"] == "harbour_bath":
                baths_out.append({"id": it["id"], "name": it["name"], "short": it["short"], "visits": it.get("visits", 300000), "detail": it["detail"], "x": round(x, 2), "y": round(y, 2), "cell": cell, "state": abbr})

        # Pick closest KU campus id for cbsa field
        nearest_c = min(cities_json, key=lambda c: math.hypot(c["x"] - x, c["y"] - y))["id"]
        wonders_list.append({
            "id": it["id"], "name": it["name"], "short": it["short"], "kind": it["kind"], "rule": it["rule"], "rank": rk,
            "metrics": metrics, "x": round(x, 2), "y": round(y, 2), "cell": cell, "cells": cells,
            "county": kv, "cbsa": nearest_c, "state": abbr, "curated": True, "listed_as": it["detail"],
        })

    write_web("wonders.json", {
        "version": 1,
        "vintage": {
            "parks": "KU Botanical Gardens, Københavns Kommune & Frederiksberg Parks (2025)",
            "universities": "University of Copenhagen 4 Campuses & Flagship Buildings (1479–2025)",
            "nnf": "Novo Nordisk Foundation Research Centres & Flagship Grants at KU (2025)",
            "landmarks": "KU Museums, Royal Library & Copenhagen Architectural Heritage",
        },
        "sources": ["ku_sites", "cph_gis"],
        "rules": [
            {"id": "ku_campus", "kind": "university", "year": 2025, "text": "University of Copenhagen's 10 signature campus buildings across City, North, Frederiksberg & South Campuses (from Frue Plads 1479 to Mærsk Tower & CPSC)."},
            {"id": "nnf_center", "kind": "nnf_center", "curated": True, "text": "Novo Nordisk Foundation & flagship research centres hosted at KU: CPR, CBMR, reNEW, NQCP Quantum, Globe/GeoGenetics & Pioneer Centre for AI."},
            {"id": "landmark", "kind": "landmark", "curated": True, "text": "Historic KU observatories, libraries & icons: Rundetårn (1642), Black Diamond, Medical Museion, Carlsberg Research Lab (home of the pH scale!) & CopenHill."},
            {"id": "park_bath", "kind": "natural", "kinds": ["natural", "harbour_bath"], "year": 2025, "text": "Botanical Garden, Landbohøjskolens Have, Fælledparken, Frederiksberg Have, Amager Fælled & clean Copenhagen Harbour Baths."},
        ],
        "national": {
            "park_visits": sum(it.get("visits", 0) for it in sites["wonders"] if it["kind"] in ("natural", "harbour_bath")),
            "park_visits_year": 2024,
            "r1_universities": 4,
            "nnf_centers": len(nnf_out),
            "harbour_baths": len(baths_out),
            "museum_visits": 3800000,
        },
        "nnf_centers": nnf_out,
        "harbour_baths": baths_out,
        "wonders": wonders_list,
    })

    # --- 5. disasters.json (Copenhagen Cloudbursts & Baltic Storm Surges 2011–2024) ---
    st_counts = {d["abbr"]: {"total": 0, "statewide": 0, "by_type": {"hurricane": 0, "flood": 0, "fire": 0, "severe_storm": 0, "winter": 0, "other": 0}} for d in DISTRICTS}
    st_costs = {d["abbr"]: {"count": {"flooding": 0, "severe_storm": 0, "wildfire": 0}, "cost_usd": {"flooding": 0, "severe_storm": 0, "wildfire": 0}} for d in DISTRICTS}
    by_year: dict[int, dict] = defaultdict(lambda: {"events": 0, "cost_usd": 0})
    recent_out = []
    dist_ev_cnt = Counter()
    dist_ev_by_type = defaultdict(Counter)
    dist_ev_last: dict[str, str | None] = {}

    for ev in sorted(sites["weather_events"], key=lambda e: e["date"], reverse=True):
        etype = ev["type"]
        ev_abbrs = [DISTRICT_BY_FIPS[f]["abbr"] for f in ev["districts"] if f in DISTRICT_BY_FIPS]
        per_cost = round(ev["cost_dkk"] / max(1, len(ev_abbrs)))
        noaa_k = "flooding" if etype in ("flood", "hurricane") else "severe_storm"
        for fips, abbr in zip(ev["districts"], ev_abbrs):
            st_counts[abbr]["total"] += 1
            st_counts[abbr]["by_type"][etype] += 1
            st_costs[abbr]["count"][noaa_k] += 1
            st_costs[abbr]["cost_usd"][noaa_k] += per_cost
            dist_ev_cnt[fips] += 1
            dist_ev_by_type[fips][etype] += 1
            if fips not in dist_ev_last or ev["date"] > (dist_ev_last[fips] or ""):
                dist_ev_last[fips] = ev["date"]
        yr = int(ev["date"][:4])
        by_year[yr]["events"] += 1
        by_year[yr]["cost_usd"] += ev["cost_dkk"]
        inc_lbl = {"flood": "Extreme Cloudburst (Skybrud)", "hurricane": "Baltic Storm Surge (Stormflod)", "severe_storm": "Windstorm", "other": "Nordic Heatwave"}.get(etype, "Weather")
        recent_out.append({
            "disaster": ev["id"], "type": etype, "incident_type": inc_lbl, "title": ev["name"], "date": ev["date"],
            "state": ev_abbrs[0] if ev_abbrs else "IND",
            "counties": [], "statewide": len(ev_abbrs) >= 8, "areas": len(ev_abbrs),
        })

    # Per-kvarter rows mapped from parent district
    kv_dist: dict[int, int] = {}
    for i in range(grid.size):
        if owner[i] >= 0 and county_arr[i] >= 0 and county_arr[i] not in kv_dist:
            kv_dist[county_arr[i]] = owner[i]

    dis_rows = []
    for ki, kcode in enumerate(kv_codes):
        si = kv_dist.get(ki, 0)
        dfips = DISTRICTS[si]["fips"]
        bc = dist_ev_by_type[dfips]
        dis_rows.append([kcode, dist_ev_cnt[dfips], bc["hurricane"], bc["flood"], 0, bc["severe_storm"], 0, bc["other"], dist_ev_last.get(dfips)])

    costliest = sorted(sites["weather_events"], key=lambda e: -e["cost_dkk"])[:8]
    write_web("disasters.json", {
        "version": 1,
        "sources": ["ku_sites"],
        "vintage": {"fema": "DMI & Københavns Kommune Cloudburst / Storm Surge Record (2011–2024)", "noaa": "Estimated insured & municipal costs (DKK)"},
        "fema": {
            "window": ["2011-07-02", "2024-12-31"], "as_of": "2024-12-31",
            "rule": "Major Copenhagen cloudbursts (skybrud), Baltic storm surges (stormflod) and windstorms driving the city's 300-project Cloudburst Management Plan.",
            "types": [
                {"id": "flood", "name": "Extreme Cloudbursts (Skybrud)", "incident_types": ["Cloudburst"]},
                {"id": "hurricane", "name": "Baltic Storm Surges (Stormflod)", "incident_types": ["Storm Surge"]},
                {"id": "severe_storm", "name": "North Sea Windstorms", "incident_types": ["Windstorm"]},
                {"id": "other", "name": "Nordic Heatwaves & Drought", "incident_types": ["Heatwave"]},
            ],
            "counties": {"columns": ["geoid", "total", "hurricane", "flood", "fire", "severe_storm", "winter", "other", "last_date"], "rows": dis_rows},
            "states": st_counts, "recent_days": 3650, "recent": recent_out[:8],
        },
        "noaa": {
            "years": [2011, 2024], "final": True, "unit": "DKK (estimated damage)",
            "rule": "Major Copenhagen cloudburst & storm surge damages (2011–2024), led by the 2 July 2011 150 mm cloudburst (6.2B kr.).",
            "types": [
                {"id": "flooding", "name": "Cloudbursts & Storm Surges"},
                {"id": "severe_storm", "name": "Windstorms & Heatwaves"},
            ],
            "states": st_costs,
            "national": {
                "events": len(sites["weather_events"]),
                "cost_usd": sum(e["cost_dkk"] for e in sites["weather_events"]),
                "deaths": 0,
                "by_year": [{"year": yr, **d} for yr, d in sorted(by_year.items())],
                "costliest": [
                    {"name": e["name"], "type": e["type"], "begin": e["date"], "cost_usd": e["cost_dkk"], "deaths": 0}
                    for e in costliest
                ],
            },
        },
    })
    print(f"    infra: {len(road_links)} cycle links, {len(rail_links)} Metro/S-tog links, {len(ports_out)} harbour piers, {len(airports_out)} rail hubs · corridors: {len(routes_out)} · wonders: {len(wonders_list)} · weather: {len(sites['weather_events'])}")
