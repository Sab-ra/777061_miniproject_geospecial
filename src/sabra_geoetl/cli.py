from __future__ import annotations

import argparse
from pathlib import Path

from .io_config import load_config
from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="metricsat-geoetl",
        description="Public STAC → NDVI ETL demo pipeline",
    )
    parser.add_argument(
        "run",
        nargs="?",
        help="Run the pipeline",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to pipeline YAML config",
    )

    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[2]
    config_path = (project_root / args.config).resolve()

    config = load_config(config_path)
    run_pipeline(config=config, project_root=project_root)


if __name__ == "__main__":
    main()
