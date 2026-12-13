
from pathlib import Path
import math

import pandas as pd
from pandas.api.types import is_numeric_dtype, is_bool_dtype

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.dataset_profile import DatasetProfile


def _safe_value(value):
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


def profile_dataset(dataset: Dataset, db: Session):
    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found",
        )

    try:
        # Read the uploaded dataset
        if dataset.file_format == "csv":
            df = pd.read_csv(file_path)

        elif dataset.file_format == "xlsx":
            df = pd.read_excel(file_path)

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported dataset format",
            )

        # Generate column-level profiles
        column_profiles = []

        for column in df.columns:
            series = df[column]
            missing = int(series.isna().sum())

            column_info = {
                "column_name": str(column),
                "data_type": str(series.dtype),
                "missing_values": missing,
                "missing_percentage": round(
                    (missing / len(df)) * 100, 2
                ) if len(df) else 0,
                "unique_values": int(series.nunique()),
            }

            # Calculate statistics for numeric columns
            if (
                is_numeric_dtype(series)
                and not is_bool_dtype(series)
            ):
                numeric = series.dropna()

                if not numeric.empty:
                    column_info["statistics"] = {
                        "mean": _safe_value(numeric.mean()),
                        "median": _safe_value(numeric.median()),
                        "min": _safe_value(numeric.min()),
                        "max": _safe_value(numeric.max()),
                    }
                else:
                    column_info["statistics"] = {
                        "mean": None,
                        "median": None,
                        "min": None,
                        "max": None,
                    }

            column_profiles.append(column_info)

        # Prepare overall profile
        profile_data = {
            "dataset_id": str(dataset.id),
            "filename": dataset.original_filename,
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "columns": column_profiles,
        }

        # Check whether a profile already exists
        existing_profile = db.scalar(
            select(DatasetProfile).where(
                DatasetProfile.dataset_id == dataset.id
            )
        )

        # Update existing profile
        if existing_profile:
            existing_profile.total_rows = profile_data["total_rows"]
            existing_profile.total_columns = profile_data["total_columns"]
            existing_profile.duplicate_rows = profile_data["duplicate_rows"]
            existing_profile.column_profiles = column_profiles

        # Otherwise, create a new profile
        else:
            new_profile = DatasetProfile(
                dataset_id=dataset.id,
                total_rows=profile_data["total_rows"],
                total_columns=profile_data["total_columns"],
                duplicate_rows=profile_data["duplicate_rows"],
                column_profiles=column_profiles,
            )

            db.add(new_profile)

        db.commit()

        return profile_data

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Unable to profile dataset. Check whether the file is valid.",
        )
