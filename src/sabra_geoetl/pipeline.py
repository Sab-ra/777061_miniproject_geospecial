from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from rich.console import Console

from .config_models import PipelineConfig
from .feature_store import append_features_parquet
from .ndvi import compute_ndvi, write_ndvi_geotiff
from .stac_search import search_best_item
from .validate import validate_ndvi


def run_pipeline(*, config: PipelineConfig, project_root: Path) -> None:
    console = Console()

    bbox = (
        config.aoi.min_lon,
        config.aoi.min_lat,
        config.aoi.max_lon,
        config.aoi.max_lat,
    )

    console.print("[bold]1) Searching STAC…[/bold]")
    selected = search_best_item(
        api_url=config.stac.api_url,
        collection=config.stac.collection,
        bbox_4326=bbox,
        datetime=config.time.datetime,
        max_cloud_cover=config.stac.max_cloud_cover,
    )
    console.print(
        {
            "item_id": selected.item_id,
            "datetime": selected.datetime,
            "cloud_cover": selected.cloud_cover,
        }
    )

    console.print("[bold]2) Computing NDVI…[/bold]")
    ndvi_result = compute_ndvi(
        red_href=selected.assets["red"],
        nir_href=selected.assets["nir"],
        bbox_4326=bbox,
    )

    out_dir = config.output.output_dir(project_root)
    ndvi_path = out_dir / config.output.ndvi_tif
    write_ndvi_geotiff(result=ndvi_result, out_path=ndvi_path)
    console.print(f"Wrote {ndvi_path}")

    console.print("[bold]3) Validating…[/bold]")
    report = validate_ndvi(
        ndvi=ndvi_result.ndvi,
        max_nodata_fraction=config.validation.max_nodata_fraction,
        min_pixels=config.validation.min_pixels,
    )
    console.print(asdict(report))

    if not report.ok:
        raise RuntimeError("Validation failed. Adjust AOI/date range or thresholds.")

    console.print("[bold]4) Writing feature store row…[/bold]")
    features_path = out_dir / config.output.features_parquet
    append_features_parquet(
        out_path=features_path,
        row={
            "item_id": selected.item_id,
            "datetime": selected.datetime,
            "cloud_cover": selected.cloud_cover,
            "bbox": list(bbox),
            "ndvi_mean": report.mean_value,
            "ndvi_min": report.min_value,
            "ndvi_max": report.max_value,
            "nodata_fraction": report.nodata_fraction,
            "ndvi_tif": str(ndvi_path.relative_to(project_root)),
        },
    )
    console.print(f"Updated {features_path}")
