from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import pandas as pd


def append_features_parquet(*, out_path: Path, row: Dict[str, Any]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df_new = pd.DataFrame([row])

    if out_path.exists():
        df_old = pd.read_parquet(out_path)
        df_all = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_all = df_new

    df_all.to_parquet(out_path, index=False)
