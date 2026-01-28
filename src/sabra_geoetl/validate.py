from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ValidationReport:
    ok: bool
    nodata_fraction: float
    pixel_count: int
    min_value: float
    max_value: float
    mean_value: float


def validate_ndvi(
    *, ndvi: np.ndarray, max_nodata_fraction: float, min_pixels: int
) -> ValidationReport:
    if ndvi.ndim != 2:
        raise ValueError("NDVI must be a 2D array")

    pixel_count = int(ndvi.size)
    if pixel_count < min_pixels:
        return ValidationReport(
            ok=False,
            nodata_fraction=1.0,
            pixel_count=pixel_count,
            min_value=float("nan"),
            max_value=float("nan"),
            mean_value=float("nan"),
        )

    nodata_mask = np.isnan(ndvi)
    nodata_fraction = float(nodata_mask.mean())

    finite = ndvi[np.isfinite(ndvi)]
    if finite.size == 0:
        return ValidationReport(
            ok=False,
            nodata_fraction=nodata_fraction,
            pixel_count=pixel_count,
            min_value=float("nan"),
            max_value=float("nan"),
            mean_value=float("nan"),
        )

    min_value = float(np.min(finite))
    max_value = float(np.max(finite))
    mean_value = float(np.mean(finite))

    range_ok = (min_value >= -1.0) and (max_value <= 1.0)
    nodata_ok = nodata_fraction <= max_nodata_fraction

    return ValidationReport(
        ok=bool(range_ok and nodata_ok),
        nodata_fraction=nodata_fraction,
        pixel_count=pixel_count,
        min_value=min_value,
        max_value=max_value,
        mean_value=mean_value,
    )
