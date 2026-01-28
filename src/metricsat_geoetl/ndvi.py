from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds


@dataclass(frozen=True)
class NdviResult:
    ndvi: np.ndarray
    transform: rasterio.Affine
    crs: rasterio.crs.CRS
    nodata_mask: np.ndarray


def _read_aoi_window_as_4326(
    *, href: str, bbox_4326: tuple[float, float, float, float]
) -> tuple[np.ndarray, rasterio.Affine, rasterio.crs.CRS]:
    """Read a single-band raster over bbox (EPSG:4326) using windowed reads."""

    with rasterio.Env(AWS_NO_SIGN_REQUEST="YES"):
        with rasterio.open(href) as src:
            dst_crs = rasterio.CRS.from_epsg(4326)
            with WarpedVRT(
                src,
                crs=dst_crs,
                resampling=Resampling.bilinear,
            ) as vrt:
                window = from_bounds(*bbox_4326, transform=vrt.transform)
                window = window.round_offsets().round_lengths()
                data = vrt.read(1, window=window, masked=True)
                transform = vrt.window_transform(window)
                return np.asarray(data), transform, vrt.crs


def compute_ndvi(
    *, red_href: str, nir_href: str, bbox_4326: tuple[float, float, float, float]
) -> NdviResult:
    red, transform, crs = _read_aoi_window_as_4326(href=red_href, bbox_4326=bbox_4326)
    nir, _, _ = _read_aoi_window_as_4326(href=nir_href, bbox_4326=bbox_4326)

    red_f = red.astype("float32")
    nir_f = nir.astype("float32")

    denom = nir_f + red_f
    with np.errstate(divide="ignore", invalid="ignore"):
        ndvi = (nir_f - red_f) / denom

    nodata_mask = np.isnan(ndvi) | np.isinf(ndvi)
    ndvi = np.where(nodata_mask, np.nan, ndvi)

    return NdviResult(ndvi=ndvi, transform=transform, crs=crs, nodata_mask=nodata_mask)


def write_ndvi_geotiff(
    *, result: NdviResult, out_path: Path, compress: str = "deflate"
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)

    height, width = result.ndvi.shape

    profile = {
        "driver": "GTiff",
        "height": height,
        "width": width,
        "count": 1,
        "dtype": "float32",
        "crs": result.crs,
        "transform": result.transform,
        "nodata": np.nan,
        "compress": compress,
        "tiled": True,
        "blockxsize": 256,
        "blockysize": 256,
    }

    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(result.ndvi.astype("float32"), 1)
