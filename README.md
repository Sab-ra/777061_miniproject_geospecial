# Mini project: Public STAC → Geospatial ETL → Validated Features (NDVI)

This mini-project is designed to match the **Data + Geospatial Engineering Support** role:
- **Productionize remote sensing outputs**: compute NDVI from Sentinel‑2 and make it repeatable.
- **ETL/ELT workflows**: pull data from a public STAC API, transform, and store outputs.
- **Data validation**: sanity checks on outputs.
- **Feature store**: store derived features in a Parquet table.
- **Orchestration**: run as a Prefect flow (with retries/logging).
- **MLOps-ish hygiene**: packaging, pinned deps, reproducible runs, optional MLflow hooks.

## Public data source
- STAC API: EarthSearch (Element84): `https://earth-search.aws.element84.com/v1`
- Collection: Sentinel‑2 L2A
- Assets are public Cloud Optimized GeoTIFFs (COGs).

## What the pipeline does (story)
1. You provide an AOI (bounding box) and a date range.
2. We search the STAC catalog for Sentinel‑2 scenes intersecting the AOI.
3. We choose a “good” scene (lowest cloud cover).
4. We read only the needed pixels (red + nir) from the COGs.
5. We compute NDVI and write a GeoTIFF output.
6. We validate NDVI ranges and missing-data ratio.
7. We write a Parquet row into a tiny feature store table (mean NDVI, etc.).

## Quickstart

### 1) Create a virtual environment + install deps
```bash
cd 777061_miniproject_geospecial
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### 2) Run the pipeline
```bash
python -m sabra_geoetl.cli run --config config/pipeline.yaml
```

Outputs go to:
- `outputs/ndvi.tif`
- `outputs/features.parquet`

### 3) (Optional) Run via Prefect
```bash
python -m sabra_geoetl.prefect_flow
```

### 4) Run via Docker (reproducible)
```bash
docker build -t sabra-geoetl:local .
docker run --rm -v "$PWD/outputs:/app/outputs" sabra-geoetl:local
```

## Mini-project plan (phases)

### Phase A — Baseline (1–2 hours)
- [x] Repo scaffold + README + config.
- [x] STAC search + choose item.
- [x] NDVI compute + write GeoTIFF.

### Phase B — “Engineering Support” (2–4 hours)
- [x] Validation gates (nodata %, NDVI range, pixel count).
- [x] Feature store Parquet table (append per run).
- [x] CLI arguments + structured logs.

### Phase C — “Production-like” (half day)
- [ ] Prefect orchestration (retries, caching, parameters).
- [x] Dockerfile.
- [x] GitHub Actions CI (lint + quick smoke test).

### Phase D — Stretch goals (optional)
- [ ] Write output as a COG (cloud optimized).
- [ ] Add MLflow run tracking.
- [ ] Add tiling (export XYZ tiles or tile grid summaries).

## How this maps to the job description
- **Productionize model outputs** → `run_pipeline()` makes NDVI generation repeatable.
- **ETL/ELT + validation** → STAC ingest + checks + stored artifacts.
- **Convert research code** → package in `src/sabra_geoetl` + CLI.
- **Maintain geospatial stacks** → rasterio + windowed reads from COGs.
- **Orchestration** → Prefect flow.

