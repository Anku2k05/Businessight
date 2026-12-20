
from pathlib import Path
from uuid import UUID

import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.storage import UPLOAD_DIR, CLEANED_DIR
from app.models.cleaned_dataset import CleanedDataset
from app.services.dataset import get_dataset_by_id


def _safe_value(value):
    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value


def _read_dataset(file_path: str, expected_directory: Path):
    path = Path(file_path).resolve()
    expected_directory = expected_directory.resolve()

    if path.parent != expected_directory:
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset file location.",
        )

    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found.",
        )

    try:
        if path.suffix.lower() == ".csv":
            return pd.read_csv(path)

        if path.suffix.lower() == ".xlsx":
            return pd.read_excel(path)

        raise HTTPException(
            status_code=400,
            detail="Unsupported dataset format.",
        )

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read dataset file.",
        )


def _calculate_analytics(df: pd.DataFrame):
    numeric_columns = df.select_dtypes(include="number").columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool"]
    ).columns.tolist()

    numeric_statistics = {}

    for column in numeric_columns:
        series = df[column]

        numeric_statistics[column] = {
            "mean": _safe_value(series.mean()),
            "median": _safe_value(series.median()),
            "minimum": _safe_value(series.min()),
            "maximum": _safe_value(series.max()),
            "sum": _safe_value(series.sum()),
        }

    categorical_statistics = {}

    for column in categorical_columns:
        series = df[column].dropna()
        modes = series.mode()

        categorical_statistics[column] = {
            "unique_values": int(series.nunique()),
            "most_common_value": (
                _safe_value(modes.iloc[0]) if not modes.empty else None
            ),
            "top_values": [
                {
                    "value": _safe_value(value),
                    "count": int(count),
                }
                for value, count in series.value_counts().head(5).items()
            ],
        }

    missing_values = {
        column: int(count)
        for column, count in df.isna().sum().items()
        if count > 0
    }

    return {
        "summary": {
            "total_rows": int(len(df)),
            "total_columns": int(len(df.columns)),
            "numeric_columns": len(numeric_columns),
            "categorical_columns": len(categorical_columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "missing_cells": int(df.isna().sum().sum()),
        },
        "numeric_statistics": numeric_statistics,
        "categorical_statistics": categorical_statistics,
        "missing_values": missing_values,
    }


def get_dataset_analytics(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
    cleaned_dataset_id: UUID | None = None,
):
    dataset = get_dataset_by_id(
        db=db,
        organization_id=organization_id,
        dataset_id=dataset_id,
    )

    if cleaned_dataset_id is None:
        df = _read_dataset(dataset.file_path, UPLOAD_DIR)
        version = "original"
        analysed_dataset_id = dataset.id
        filename = dataset.original_filename

    else:
        cleaned_dataset = db.scalar(
            select(CleanedDataset).where(
                CleanedDataset.id == cleaned_dataset_id,
                CleanedDataset.original_dataset_id == dataset.id,
            )
        )

        if not cleaned_dataset:
            raise HTTPException(
                status_code=404,
                detail="Cleaned dataset not found.",
            )

        df = _read_dataset(cleaned_dataset.file_path, CLEANED_DIR)
        version = "cleaned"
        analysed_dataset_id = cleaned_dataset.id
        filename = cleaned_dataset.stored_filename

    return {
        "original_dataset_id": dataset.id,
        "analysed_dataset_id": analysed_dataset_id,
        "filename": filename,
        "version": version,
        **_calculate_analytics(df),
    }


def _apply_filters(df: pd.DataFrame, filters: list):
    for condition in filters:
        column = condition.column
        operator = condition.operator
        value = condition.value

        if column not in df.columns:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown filter column: {column}",
            )

        series = df[column]

        try:
            if operator == "eq":
                mask = series == value
            elif operator == "neq":
                mask = series != value
            elif operator == "gt":
                mask = series > value
            elif operator == "gte":
                mask = series >= value
            elif operator == "lt":
                mask = series < value
            elif operator == "lte":
                mask = series <= value
            elif operator == "contains":
                mask = series.astype("string").str.contains(
                    str(value), case=False, na=False
                )
            elif operator == "is_null":
                mask = series.isna()
            elif operator == "not_null":
                mask = series.notna()
            else:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unsupported filter operator: {operator}",
                )

            df = df.loc[mask]

        except HTTPException:
            raise
        except (TypeError, ValueError):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid filter value for column: {column}",
            )

    return df


def query_dataset_analytics(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
    request,
    cleaned_dataset_id: UUID | None = None,
):
    dataset = get_dataset_by_id(
        db=db,
        organization_id=organization_id,
        dataset_id=dataset_id,
    )

    if cleaned_dataset_id is None:
        df = _read_dataset(dataset.file_path, UPLOAD_DIR)
        version = "original"
        analysed_dataset_id = dataset.id
    else:
        cleaned_dataset = db.scalar(
            select(CleanedDataset).where(
                CleanedDataset.id == cleaned_dataset_id,
                CleanedDataset.original_dataset_id == dataset.id,
            )
        )

        if not cleaned_dataset:
            raise HTTPException(
                status_code=404,
                detail="Cleaned dataset not found.",
            )

        df = _read_dataset(cleaned_dataset.file_path, CLEANED_DIR)
        version = "cleaned"
        analysed_dataset_id = cleaned_dataset.id

    df = _apply_filters(df, request.filters)

    if not request.group_by:
        raise HTTPException(
            status_code=400,
            detail="At least one group_by column is required.",
        )

    for column in request.group_by:
        if column not in df.columns:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown grouping column: {column}",
            )

    metric = request.metric_column
    operation = request.aggregation

    if operation != "count":
        if not metric or metric not in df.columns:
            raise HTTPException(
                status_code=400,
                detail="A valid metric_column is required.",
            )

        if operation in {"sum", "mean"} and not pd.api.types.is_numeric_dtype(
            df[metric]
        ):
            raise HTTPException(
                status_code=400,
                detail=f"{operation} requires a numeric column.",
            )

    if operation == "count":
        if metric:
            if metric not in df.columns:
                raise HTTPException(
                    status_code=400,
                    detail=f"Unknown metric column: {metric}",
                )
            grouped = df.groupby(
                request.group_by, dropna=False
            )[metric].count()
        else:
            grouped = df.groupby(
                request.group_by, dropna=False
            ).size()

    else:
        grouped = df.groupby(
            request.group_by, dropna=False
        )[metric].agg(operation)

    grouped = grouped.sort_values(ascending=False).head(request.limit)

    results = []

    for key, value in grouped.items():
        key_values = key if isinstance(key, tuple) else (key,)

        group_values = {
            column: _safe_value(group_value)
            for column, group_value in zip(request.group_by, key_values)
        }

        results.append({
            "group": group_values,
            "value": _safe_value(value),
        })

    chart_data = [
        {
            "label": " / ".join(
                str(value) if value is not None else "Missing"
                for value in item["group"].values()
            ),
            "value": item["value"],
        }
        for item in results
    ]

    return {
        "original_dataset_id": dataset.id,
        "analysed_dataset_id": analysed_dataset_id,
        "version": version,
        "filtered_rows": int(len(df)),
        "group_by": request.group_by,
        "metric_column": metric,
        "aggregation": operation,
        "chart_type": request.chart_type,
        "results": results,
        "chart_data": chart_data,
    }
