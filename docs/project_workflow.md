
# sabra-geoetl — Class diagram

This document shows the main classes/data models in the project and how they connect.

```mermaid
classDiagram
	direction LR

	class PipelineConfig
	class StacConfig {
		+str api_url
		+str collection
		+float max_cloud_cover
	}
	class AoiConfig {
		+List~float~ bbox
		+float min_lon
		+float min_lat
		+float max_lon
		+float max_lat
	}
	class TimeConfig {
		+str datetime
	}
	class OutputConfig {
		+str dir
		+str ndvi_tif
		+str features_parquet
		+Path output_dir(project_root)
	}
	class ValidationConfig {
		+float max_nodata_fraction
		+int min_pixels
	}

	class SelectedItem {
		+str item_id
		+str datetime
		+float cloud_cover
		+int proj_epsg
		+Dict~str,str~ assets
	}

	class NdviResult {
		+ndarray ndvi
		+Affine transform
		+CRS crs
		+ndarray nodata_mask
	}

	class ValidationReport {
		+bool ok
		+float nodata_fraction
		+int pixel_count
		+float min_value
		+float max_value
		+float mean_value
	}

	class io_config {
		+load_config(config_path) PipelineConfig
	}
	class stac_search {
		+search_best_item(...) SelectedItem
	}
	class ndvi {
		+compute_ndvi(...) NdviResult
		+write_ndvi_geotiff(result,out_path)
	}
	class validate {
		+validate_ndvi(ndvi,max_nodata_fraction,min_pixels) ValidationReport
	}
	class feature_store {
		+append_features_parquet(out_path,row)
	}
	class pipeline {
		+run_pipeline(config,project_root)
	}

	PipelineConfig *-- StacConfig : stac
	PipelineConfig *-- AoiConfig : aoi
	PipelineConfig *-- TimeConfig : time
	PipelineConfig *-- OutputConfig : output
	PipelineConfig *-- ValidationConfig : validation

	io_config ..> PipelineConfig : returns
	pipeline ..> PipelineConfig : uses
	pipeline ..> stac_search : calls
	stac_search ..> SelectedItem : returns
	pipeline ..> ndvi : calls
	ndvi ..> NdviResult : returns
	pipeline ..> validate : calls
	validate ..> ValidationReport : returns
	pipeline ..> feature_store : calls
```

How to read this diagram (very simply):
- `PipelineConfig` is the “recipe card” loaded from YAML.
- `run_pipeline()` is the “factory line” that calls the other modules.
- `SelectedItem` is the chosen satellite scene from STAC.
- `NdviResult` is the computed NDVI raster + georeferencing.
- `ValidationReport` is the quality gate that decides if the run is acceptable.

# sabra-geoetl — Process flow

This shows what happens during a normal run from CLI/Docker.

```mermaid
flowchart TD
  A["Start: user runs CLI or Docker"] --> B["Load YAML config"]
  B --> C["Build AOI bbox (EPSG 4326)"]
  C --> D["Search STAC catalog"]
  D --> E{"Any scenes found?"}
  E -- "No" --> X["Stop with error: widen date range / increase cloud threshold"]
  E -- "Yes" --> F["Pick best scene (lowest cloud cover)"]
  F --> G["Get asset URLs: red + nir"]
  G --> H["Read raster windows for AOI"]
  H --> I["Compute NDVI per pixel"]
  I --> J["Write outputs/ndvi.tif"]
  J --> K["Validate NDVI (range, nodata fraction, pixel count)"]
  K --> L{"Validation ok?"}
  L -- "No" --> Y["Stop with error: validation failed"]
  L -- "Yes" --> M["Append a feature row to outputs/features.parquet"]
  M --> N["End: success"]

  %% Notes / side effects
  D -. "uses" .-> S["Public STAC API (EarthSearch)"]
  H -. "reads" .-> T["Public COG assets in cloud storage"]
  J -. "creates" .-> U["GeoTIFF artifact (NDVI map)"]
  M -. "updates" .-> V["Parquet table (feature store style)"]
```

# sabra-geoetl — User interaction (sequence)

This shows the interaction between the user, the CLI, the pipeline, and external systems during a run.

```mermaid
sequenceDiagram
  autonumber
  actor User
  participant CLI as sabra_geoetl.cli
  participant CFG as io_config
  participant PIPE as pipeline.run_pipeline
  participant STAC as stac_search
  participant API as EarthSearch STAC API
  participant NDVI as ndvi
  participant VAL as validate
  participant FS as feature_store
  participant OUT as outputs

  User->>CLI: run --config config/pipeline.yaml
  CLI->>CFG: load_config(config_path)
  CFG-->>CLI: PipelineConfig
  CLI->>PIPE: run_pipeline(config, project_root)

  PIPE->>STAC: search_best_item(stac, aoi, time)
  STAC->>API: /search (bbox + datetime + cloud filter)
  API-->>STAC: STAC Items

  alt No scenes found
    STAC-->>PIPE: Error (no items)
    PIPE-->>CLI: raise RuntimeError
    CLI-->>User: Print error and exit non-zero
  else Scene selected
    STAC-->>PIPE: SelectedItem(assets.red, assets.nir, metadata)
    PIPE->>NDVI: compute_ndvi(red_href, nir_href, bbox)
    NDVI-->>PIPE: NdviResult(ndvi array + georef)

    PIPE->>OUT: write NDVI GeoTIFF (outputs/ndvi.tif)
    PIPE->>VAL: validate_ndvi(ndvi, thresholds)
    VAL-->>PIPE: ValidationReport(ok / stats)

    alt Validation failed
      PIPE-->>CLI: raise RuntimeError
      CLI-->>User: Print validation details and exit
    else Validation ok
      PIPE->>FS: append_features_parquet(outputs/features.parquet, row)
      FS->>OUT: Update Parquet table
      CLI-->>User: Done (paths + selected scene id)
    end
  end
```



