from __future__ import annotations

from pathlib import Path
from typing import List

from pydantic import BaseModel, Field


class StacConfig(BaseModel):
    api_url: str
    collection: str
    max_cloud_cover: float = Field(ge=0, le=100)


class AoiConfig(BaseModel):
    bbox: List[float] = Field(min_length=4, max_length=4)

    @property
    def min_lon(self) -> float:
        return float(self.bbox[0])

    @property
    def min_lat(self) -> float:
        return float(self.bbox[1])

    @property
    def max_lon(self) -> float:
        return float(self.bbox[2])

    @property
    def max_lat(self) -> float:
        return float(self.bbox[3])


class TimeConfig(BaseModel):
    datetime: str


class OutputConfig(BaseModel):
    dir: str
    ndvi_tif: str
    features_parquet: str

    def output_dir(self, project_root: Path) -> Path:
        return (project_root / self.dir).resolve()


class ValidationConfig(BaseModel):
    max_nodata_fraction: float = Field(ge=0, le=1)
    min_pixels: int = Field(ge=1)


class PipelineConfig(BaseModel):
    stac: StacConfig
    aoi: AoiConfig
    time: TimeConfig
    output: OutputConfig
    validation: ValidationConfig
