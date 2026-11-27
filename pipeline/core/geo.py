"""Albers equal-area projection centred on Greater Copenhagen & Frederiksberg, plus polygon spatial helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .hexgrid import HexGrid

EARTH_R_KM = 6371.0088

# Standard parallels bracketing Greater Copenhagen & Frederiksberg (55.63..55.73°N)
LAT1 = 55.65
LAT2 = 55.71
LAT0 = 55.68
LON0 = 12.56


class AlbersCph:
    def __init__(self, lat1=LAT1, lat2=LAT2, lat0=LAT0, lon0=LON0):
        self.lat1, self.lat2, self.lat0, self.lon0 = lat1, lat2, lat0, lon0
        p1, p2, p0 = map(math.radians, (lat1, lat2, lat0))
        self.n = 0.5 * (math.sin(p1) + math.sin(p2))
        self.c = math.cos(p1) ** 2 + 2.0 * self.n * math.sin(p1)
        self.rho0 = EARTH_R_KM * math.sqrt(self.c - 2.0 * self.n * math.sin(p0)) / self.n
        self.lon0_rad = math.radians(lon0)

    def forward(self, lon: float, lat: float) -> tuple[float, float]:
        rho = EARTH_R_KM * math.sqrt(max(0.0, self.c - 2.0 * self.n * math.sin(math.radians(lat)))) / self.n
        th = self.n * (math.radians(lon) - self.lon0_rad)
        return rho * math.sin(th), self.rho0 - rho * math.cos(th)


@dataclass
class MapProjection:
    min_x: float
    max_y: float
    margin: float
    lat1: float = LAT1
    lat2: float = LAT2
    lat0: float = LAT0
    lon0: float = LON0
    type: str = "albers"

    def __post_init__(self) -> None:
        self._albers = AlbersCph(self.lat1, self.lat2, self.lat0, self.lon0)

    def __call__(self, lon: float, lat: float) -> tuple[float, float]:
        x, y = self._albers.forward(lon, lat)
        return (x - self.min_x + self.margin, self.max_y - y + self.margin)

    def to_dict(self) -> dict:
        return {
            "type": "albers",
            "lat1": self.lat1,
            "lat2": self.lat2,
            "lat0": self.lat0,
            "lon0": self.lon0,
            "min_x": self.min_x,
            "max_y": self.max_y,
            "margin": self.margin,
        }


def _ring_area(ring: list[tuple[float, float]]) -> float:
    a = 0.0
    n = len(ring)
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return 0.5 * a


def _point_in_ring(x: float, y: float, ring: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside


class Shape:
    """Multi-ring polygon in projected km coordinates (even-odd fill handles holes)."""

    def __init__(self, rings: list[list[tuple[float, float]]]):
        self.rings = [r for r in rings if len(r) >= 3]
        xs = [p[0] for r in self.rings for p in r]
        ys = [p[1] for r in self.rings for p in r]
        if xs:
            self.bbox = (min(xs), min(ys), max(xs), max(ys))
        else:
            self.bbox = (0.0, 0.0, 0.0, 0.0)
        self.area = sum(abs(_ring_area(r)) for r in self.rings)

    def contains(self, x: float, y: float) -> bool:
        x0, y0, x1, y1 = self.bbox
        if x < x0 or x > x1 or y < y0 or y > y1:
            return False
        inside = False
        for r in self.rings:
            if _point_in_ring(x, y, r):
                inside = not inside
        return inside


class ShapeIndex:
    """Uniform spatial grid accelerating point-in-polygon queries."""

    def __init__(self, shapes: list[Shape], cell_km: float = 0.5):
        self.shapes = shapes
        self.cell = cell_km
        self.bins: dict[tuple[int, int], list[int]] = {}
        for idx, sh in enumerate(shapes):
            x0, y0, x1, y1 = sh.bbox
            c0, c1 = int(math.floor(x0 / cell_km)), int(math.floor(x1 / cell_km))
            r0, r1 = int(math.floor(y0 / cell_km)), int(math.floor(y1 / cell_km))
            for r in range(r0, r1 + 1):
                for c in range(c0, c1 + 1):
                    self.bins.setdefault((c, r), []).append(idx)

    def locate(self, x: float, y: float) -> int:
        cands = self.bins.get((int(math.floor(x / self.cell)), int(math.floor(y / self.cell))))
        if not cands:
            return -1
        for idx in cands:
            if self.shapes[idx].contains(x, y):
                return idx
        return -1

    def locate_all(self, x: float, y: float) -> list[int]:
        cands = self.bins.get((int(math.floor(x / self.cell)), int(math.floor(y / self.cell))))
        if not cands:
            return []
        return [idx for idx in cands if self.shapes[idx].contains(x, y)]


def extract_rings(geom: dict) -> list[list[tuple[float, float]]]:
    """Flatten GeoJSON Polygon/MultiPolygon into list of (lon, lat) rings."""
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    rings: list[list[tuple[float, float]]] = []
    if gtype == "Polygon":
        for r in coords:
            rings.append([(pt[0], pt[1]) for pt in r])
    elif gtype == "MultiPolygon":
        for poly in coords:
            for r in poly:
                rings.append([(pt[0], pt[1]) for pt in r])
    return rings


def nearest_land(grid: HexGrid, owner: list[int], x: float, y: float, prefer_state: int | None = None) -> int:
    """Nearest owned land cell to (x, y), preferring `prefer_state` if within ~1.2 km."""
    c0 = grid.cell_at(x, y)
    if 0 <= c0 < grid.size and owner[c0] >= 0 and (prefer_state is None or owner[c0] == prefer_state):
        return c0
    best_pref = (-1, 1e18)
    best_any = (-1, 1e18)
    for i in range(grid.size):
        o = owner[i]
        if o < 0:
            continue
        cx, cy = grid.center(*grid.col_row(i))
        d2 = (cx - x) ** 2 + (cy - y) ** 2
        if d2 < best_any[1]:
            best_any = (i, d2)
        if prefer_state is not None and o == prefer_state and d2 < best_pref[1]:
            best_pref = (i, d2)
    if best_pref[0] >= 0 and best_pref[1] <= 1.5 ** 2:
        return best_pref[0]
    return best_any[0]
