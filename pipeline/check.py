"""Validate web/data/*.json against the kuciv data contracts and guard against constant lenses."""

from __future__ import annotations

import json
from pathlib import Path

from .core.paths import WEB_DATA

REQUIRED = ["world.json", "cities.json", "states.json", "nation.json", "lenses.json", "sources.json"]
OPTIONAL = [
    "resources.json", "counties.json", "citizens.json", "districts.json",
    "infrastructure.json", "trade.json", "military.json", "wonders.json",
    "disasters.json", "science.json", "society.json",
]


def run_check(web_dir: Path = WEB_DATA) -> int:
    fails, warns, passes = 0, 0, 0

    def ok(msg):
        nonlocal passes
        passes += 1
        print(f"  PASS  {msg}")

    def warn(msg):
        nonlocal warns
        warns += 1
        print(f"  WARN  {msg}")

    def fail(msg):
        nonlocal fails
        fails += 1
        print(f"  FAIL  {msg}")

    print("\n[kuciv contract check]")
    docs = {}
    for fn in REQUIRED + OPTIONAL:
        p = web_dir / fn
        if not p.exists():
            (fail if fn in REQUIRED else warn)(f"{fn}: missing")
            continue
        docs[fn] = json.loads(p.read_text(encoding="utf-8"))

    w = docs.get("world.json")
    if not w:
        return 1
    g = w["grid"]
    n = g["cols"] * g["rows"]
    owner = w["owner"]
    cph_cells = sum(1 for o in owner if o >= 0)
    frb_cells = sum(1 for o in owner if o == 10)
    for_cells = sum(1 for o in owner if o == -2)
    lake_cells = sum(1 for wt in w["water"] if wt == 3)
    if len(owner) != n or len(w["water"]) != n or len(w["cover"]) != n or len(w["elev"]) != n:
        fail("world.json: per-cell array length mismatch")
    else:
        ok(f"world.json: {g['cols']}×{g['rows']} grid (R={g['radius']*1000:.0f}m), {cph_cells:,} CPH+FRB hexes (Frederiksberg={frb_cells}), {lake_cells} lake/Søerne hexes, {for_cells:,} neighbour hexes, {len(w['states'])} districts, {len(w['counties'])} neighbourhoods")

    if frb_cells < 50:
        fail(f"world.json: Frederiksberg missing or tiny ({frb_cells} hexes)")
    else:
        ok(f"world.json: Frederiksberg cleanly represented ({frb_cells} hexes)")

    wet_land = sum(1 for o, wt in zip(owner, w["water"]) if o != -1 and wt != 0)
    dry_water = sum(1 for o, wt in zip(owner, w["water"]) if o == -1 and wt == 0)
    if wet_land or dry_water:
        fail(f"world.json: owner/water mismatch ({wet_land} wet land, {dry_water} dry water)")
    else:
        ok("world.json: owner/water arrays consistent across all cells")

    cities = docs.get("cities.json") or []
    caps = [c["name"] for c in cities if c.get("capital")]
    if len(caps) != 1:
        fail(f"cities.json: expected 1 capital, got {caps}")
    bad_cells = [c["name"] for c in cities if not (0 <= c["cell"] < n and owner[c["cell"]] >= 0)]
    if bad_cells:
        fail(f"cities.json: hubs on non-land cells: {bad_cells[:5]}")
    else:
        ok(f"cities.json: {len(cities)} KU campus hubs & partner precincts (capital: {caps[0]})")

    states = docs.get("states.json") or []
    if len(states) != len(w["states"]):
        fail(f"states.json: {len(states)} districts != {len(w['states'])} world districts")
    else:
        ok(f"states.json: {len(states)} Copenhagen+Frederiksberg districts, pop={sum(s['population'] for s in states):,}")

    lenses = docs.get("lenses.json") or {}
    l_list = lenses.get("lenses", [])
    bad_l = [l["id"] for l in l_list if len(l["values"]) != n]
    const_l = [l["id"] for l in l_list if len({v for v in l["values"] if v is not None}) <= 1]
    if bad_l or const_l:
        fail(f"lenses.json: bad length={bad_l}, constant/empty={const_l}")
    else:
        ok(f"lenses.json: {len(l_list)} non-constant lenses across {len(lenses.get('groups', []))} groups")

    for fn in OPTIONAL:
        d = docs.get(fn)
        if not d:
            continue
        if fn == "counties.json":
            ok(f"counties.json: {len(d['rows'])} neighbourhoods × {len(d['columns'])} columns")
        elif fn == "resources.json":
            ok(f"resources.json: {len(d['types'])} types, {len(d['items'])} energy/cooling/climate sites")
        elif fn == "citizens.json":
            ok(f"citizens.json: {len(d['cities'])} KU campus hubs with role/commute rows")
        elif fn == "districts.json":
            ok(f"districts.json: {len(d['cities'])} campus hubs, {len(d['catalog'])} academic district types")
        elif fn == "infrastructure.json":
            ok(f"infrastructure.json: {len(d['roads'])} cycle links, {len(d['rail'])} Metro/S-tog links, {len(d['ports'])} harbour piers, {len(d['airports'])} rail hubs")
        elif fn == "trade.json":
            ok(f"trade.json: {len(d['zones'])} campus zones, {len(d['routes'])} inter-campus corridors")
        elif fn == "military.json":
            ok(f"military.json: {len(d['installations'])} historic fortifications & Defence Academy sites")
        elif fn == "wonders.json":
            ok(f"wonders.json: {len(d['wonders'])} KU & Copenhagen wonders ({d['national']['nnf_centers']} NNF centres, {d['national']['harbour_baths']} harbour baths)")
        elif fn == "disasters.json":
            ok(f"disasters.json: {d['noaa']['national']['events']} historic cloudburst & storm surge events")
        elif fn == "science.json":
            ok(f"science.json: {len(d['institutions'])} CPH OpenAlex institutions, {len(d['faculties'])} KU faculties, {len(d['nnf_ladder'])} NNF tiers")
        elif fn == "society.json":
            ok(f"society.json: {len(d['nobels'])} KU Nobel Laureates, {len(d['facts'])} fascinating KU & Copenhagen facts")

    srcs = docs.get("sources.json") or []
    n_files = sum(len(s.get("files", [])) for s in srcs)
    ok(f"sources.json: {len(srcs)} data sources, {n_files} provenance-tracked raw files")

    print(f"\nSummary: {passes} PASS, {warns} WARN, {fails} FAIL")
    return 1 if fails else 0
