import io
import json
from typing import Any

import pandas as pd


def process_csv(content: bytes, filename: str) -> dict[str, Any]:
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise ValueError(f"Failed to parse CSV '{filename}': {e}")

    row_count = len(df)
    column_names = list(df.columns)
    null_counts = {col: int(df[col].isnull().sum()) for col in df.columns}

    # Infer column types
    dtypes: dict[str, str] = {}
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            dtypes[col] = "numeric"
        else:
            try:
                pd.to_datetime(df[col], errors="raise", format="mixed")
                dtypes[col] = "date"
            except (ValueError, TypeError):
                dtypes[col] = "string"

    # Numeric stats
    numeric_stats: dict[str, dict[str, float]] = {}
    for col in df.columns:
        if dtypes[col] == "numeric":
            series = df[col].dropna()
            if len(series) > 0:
                numeric_stats[col] = {
                    "min": float(series.min()),
                    "max": float(series.max()),
                    "mean": float(series.mean()),
                    "median": float(series.median()),
                }

    # pandas NaN can't be stored as JSON — round-trip through to_json converts NaN → null
    preview = json.loads(df.head(5).to_json(orient="records"))

    return {
        "row_count": row_count,
        "column_names": column_names,
        "null_counts": null_counts,
        "dtypes": dtypes,
        "numeric_stats": numeric_stats,
        "preview": preview,
    }
