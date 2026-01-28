from __future__ import annotations

from pathlib import Path

import yaml

from .config_models import PipelineConfig


def load_config(config_path: Path) -> PipelineConfig:
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return PipelineConfig.model_validate(data)
