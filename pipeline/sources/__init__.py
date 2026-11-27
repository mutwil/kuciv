"""Source registry for kuciv."""

from __future__ import annotations

from .copernicus_dem import CopernicusDem
from .worldcover import WorldCover
from .cph_gis import CphGis
from .ku_official import KuOfficial
from .ku_sites import KuSites

SOURCES = [
    CopernicusDem(),
    WorldCover(),
    CphGis(),
    KuOfficial(),
    KuSites(),
]

SOURCE_BY_ID = {s.info.id: s for s in SOURCES}
