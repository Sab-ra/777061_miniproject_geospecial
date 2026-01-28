from __future__ import annotations

from pathlib import Path

from prefect import flow, task

from .io_config import load_config
from .pipeline import run_pipeline


@task(retries=2, retry_delay_seconds=10)
def run_once(config_path: Path) -> None:
    project_root = Path(__file__).resolve().parents[2]
    config = load_config(config_path)
    run_pipeline(config=config, project_root=project_root)


@flow(name="metricsat-geoetl-demo")
def main() -> None:
    project_root = Path(__file__).resolve().parents[2]
    config_path = project_root / "config" / "pipeline.yaml"
    run_once(config_path)


if __name__ == "__main__":
    main()
