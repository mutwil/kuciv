"""ESA WorldCover 2021 (10m Sentinel-2) cropped at FULL 10m resolution over Greater Copenhagen.

Reuses the local N54E012 tile from dkciv if present, otherwise downloads from ESA S3.
"""

from __future__ import annotations

import shutil
from pathlib import Path
import numpy as np
import tifffile

from ..core.paths import INTERIM
from ..core.source import Source, SourceInfo

WC_URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N54E012_Map.tif"
DKCIV_TILE = Path("/Users/vjx443/.gemini/antigravity/scratch/dkciv/data/raw/worldcover/ESA_WorldCover_10m_2021_v200_N54E012_Map.tif")

LON0, LON1 = 12.46, 12.66
LAT0, LAT1 = 55.625, 55.735


class WorldCover(Source):
    info = SourceInfo(
        id="worldcover",
        title="ESA WorldCover 2021 v200 (10m Sentinel-2, tile N54E012)",
        publisher="European Space Agency (ESA)",
        homepage="https://esa-worldcover.org/",
        license="CC BY 4.0",
        description="Full 10m Sentinel-2 satellite land cover across Copenhagen & Frederiksberg (urban rooftops, parks, tree canopy, wetlands, lakes & Øresund).",
        used_for=["Hex land-cover classification & continuous shares", "Parks, tree canopy & built-up lenses"],
    )

    def fetch(self, force: bool = False) -> None:
        dst = self.raw_dir / "N54E012.tif"
        if dst.exists() and not force:
            return
        if DKCIV_TILE.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(DKCIV_TILE, dst)
        else:
            self.download(WC_URL, "N54E012.tif", force=force, timeout=180)

    def process(self) -> dict:
        p = self.raw_dir / "N54E012.tif"
        with tifffile.TiffFile(p) as tif:
            page = tif.pages[0]
            h, w = page.shape
            scale = page.tags["ModelPixelScaleTag"].value
            tie = page.tags["ModelTiepointTag"].value
            dx, dy = float(scale[0]), float(scale[1])
            x0, y0 = float(tie[3]), float(tie[4])
            c0 = max(0, int((LON0 - x0) / dx) - 4)
            c1 = min(w, int((LON1 - x0) / dx) + 4)
            r0 = max(0, int((y0 - LAT1) / dy) - 4)
            r1 = min(h, int((y0 - LAT0) / dy) + 4)
            # Read full 10m crop (only ~1,300 x 2,400 px -> ~3 MB!)
            arr = page.asarray()[r0:r1, c0:c1]

        INTERIM.mkdir(parents=True, exist_ok=True)
        out_npy = INTERIM / f"{self.id}.npy"
        np.save(out_npy, arr.astype(np.uint8))
        meta = {
            "vintage": "ESA WorldCover 2021 v200 (10m native)",
            "_files": ["N54E012.tif"],
            "npy": out_npy.name,
            "shape": list(arr.shape),
            "lon0": x0 + c0 * dx,
            "lat_top": y0 - r0 * dy,
            "dx": dx,
            "dy": dy,
        }
        print(f"    ESA WorldCover CPH: {arr.shape[0]}×{arr.shape[1]} px @ 10m native resolution")
        return meta
