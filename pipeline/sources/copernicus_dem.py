"""Copernicus GLO-30 30m DEM (N55E012) over Greater Copenhagen & Frederiksberg.

Decodes IEEE float32 Predictor=3 (floating-point horizontal differencing) GeoTIFF natively
with pure numpy + zlib (no imagecodecs dependency).
"""

from __future__ import annotations

import zlib
import numpy as np
import tifffile

from ..core.paths import INTERIM
from ..core.source import Source, SourceInfo

DEM_URL = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N55_00_E012_00_DEM/Copernicus_DSM_COG_10_N55_00_E012_00_DEM.tif"

# Greater Copenhagen & Frederiksberg bounding box
LON0, LON1 = 12.46, 12.66
LAT0, LAT1 = 55.625, 55.735


def _read_f32_tiff(path) -> tuple[np.ndarray, float, float, float, float]:
    """Decode Copernicus COG float32 deflate+predictor=3 tile in pure numpy+zlib."""
    with tifffile.TiffFile(path) as tif:
        page = tif.pages[0]
        h, w = page.shape
        scale = page.tags["ModelPixelScaleTag"].value
        tie = page.tags["ModelTiepointTag"].value
        dx, dy = float(scale[0]), float(scale[1])
        x0, y0 = float(tie[3]), float(tie[4])  # top-left (lon, lat)

        tw, th = page.tilewidth, page.tilelength
        out = np.zeros((h, w), dtype=np.float32)
        offsets = page.dataoffsets
        counts = page.databytecounts
        fh = tif.filehandle
        ntx = (w + tw - 1) // tw
        for ti, (off, cnt) in enumerate(zip(offsets, counts)):
            if cnt == 0:
                continue
            fh.seek(off)
            raw = zlib.decompress(fh.read(cnt))
            # TIFF Technical Note 3 floating-point predictor (byte-plane delta)
            arr = np.frombuffer(raw, dtype=np.uint8).reshape(th, 4, tw)
            # Horizontal cumsum across each row in byte-interleaved domain
            flat = arr.reshape(th, 4 * tw).astype(np.uint8)
            np.cumsum(flat, axis=1, dtype=np.uint8, out=flat)
            # Un-interleave 4 byte planes (big-endian float32) -> native float32
            b = flat.reshape(th, 4, tw).transpose(0, 2, 1).copy()
            tile_f32 = b.view(">f4").reshape(th, tw).astype(np.float32)

            ty = (ti // ntx) * th
            tx = (ti % ntx) * tw
            hh = min(th, h - ty)
            ww = min(tw, w - tx)
            out[ty : ty + hh, tx : tx + ww] = tile_f32[:hh, :ww]

    return out, x0, y0, dx, dy


class CopernicusDem(Source):
    info = SourceInfo(
        id="copernicus_dem",
        title="Copernicus GLO-30 30m Digital Elevation Model (N55E012)",
        publisher="European Space Agency (ESA) / Copernicus",
        homepage="https://spacedata.copernicus.eu/",
        license="Copernicus Open Data Licence",
        description="30-metre radar elevation over Greater Copenhagen & Frederiksberg (Valby Bakke, Frederiksberg Bakke, Bispebjerg & Bellahøj).",
        used_for=["Hex terrain elevation and hill shading", "Relief classification"],
    )

    def fetch(self, force: bool = False) -> None:
        self.download(DEM_URL, "N55_00_E012_00.tif", force=force, timeout=120)

    def process(self) -> dict:
        arr, x0, y0, dx, dy = _read_f32_tiff(self.raw_dir / "N55_00_E012_00.tif")
        h, w = arr.shape
        c0 = max(0, int((LON0 - x0) / dx) - 2)
        c1 = min(w, int((LON1 - x0) / dx) + 2)
        r0 = max(0, int((y0 - LAT1) / dy) - 2)
        r1 = min(h, int((y0 - LAT0) / dy) + 2)
        sub = arr[r0:r1, c0:c1]
        sub = np.where(np.isfinite(sub) & (sub > -500) & (sub < 500), sub, 0.0)
        INTERIM.mkdir(parents=True, exist_ok=True)
        out_npy = INTERIM / f"{self.id}.npy"
        np.save(out_npy, sub.astype(np.float32))
        meta = {
            "vintage": "Copernicus GLO-30 DEM (N55E012)",
            "_files": ["N55_00_E012_00.tif"],
            "npy": out_npy.name,
            "shape": list(sub.shape),
            "lon0": x0 + c0 * dx,
            "lat_top": y0 - r0 * dy,
            "dx": dx,
            "dy": dy,
            "min_m": round(float(sub.min()), 1),
            "max_m": round(float(sub.max()), 1),
        }
        print(f"    Copernicus DEM CPH: {sub.shape[0]}×{sub.shape[1]} px · elev {meta['min_m']}..{meta['max_m']} m")
        return meta
