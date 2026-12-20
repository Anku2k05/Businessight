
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


def detect_quality_issues(df: pd.DataFrame):
    issues = []

    # 1. Detect missing values
    for column in df.columns:
        missing = int(df[column].isna().sum())

        if missing > 0:
            missing_percentage = (
                missing / len(df) * 100 if len(df) else 0
            )

            issues.append({
                "column": str(column),
                "issue": "missing_values",
                "count": missing,
                "severity": (
                    "high" if missing_percentage > 20 else "medium"
                ),
            })

    # 2. Detect duplicate rows
    duplicate_count = int(df.duplicated().sum())

    if duplicate_count > 0:
        issues.append({
            "column": None,
            "issue": "duplicate_rows",
            "count": duplicate_count,
            "severity": "medium",
        })

    # 3. Detect constant columns
    for column in df.columns:
        if len(df) > 0 and df[column].nunique(dropna=False) <= 1:
            issues.append({
                "column": str(column),
                "issue": "constant_column",
                "count": 1,
                "severity": "low",
            })

    # 4. Detect mixed data types
    for column in df.columns:
        if df[column].dtype == "object":
            types = {
                type(value).__name__
                for value in df[column].dropna()
            }

            if len(types) > 1:
                issues.append({
                    "column": str(column),
                    "issue": "inconsistent_data_types",
                    "count": len(types),
                    "severity": "medium",
                })

    return issues


def calculate_quality_score(
    quality_issues: list,
    total_rows: int,
    total_columns: int,
):
    """
    Calculate a data quality score out of 100.

    Maximum penalties:
    Missing values: 40
    Duplicate rows: 30
    Constant columns: 10
    Inconsistent data types: 20
    """

    total_cells = total_rows * total_columns

    missing_count = sum(
        issue["count"]
        for issue in quality_issues
        if issue["issue"] == "missing_values"
    )

    duplicate_count = sum(
        issue["count"]
        for issue in quality_issues
        if issue["issue"] == "duplicate_rows"
    )

    constant_columns = sum(
        1
        for issue in quality_issues
        if issue["issue"] == "constant_column"
    )

    inconsistent_columns = sum(
        1
        for issue in quality_issues
        if issue["issue"] == "inconsistent_data_types"
    )

    # Calculate individual penalties
    missing_penalty = (
        40 * missing_count / total_cells
        if total_cells > 0 else 0
    )

    duplicate_penalty = (
        30 * duplicate_count / total_rows
        if total_rows > 0 else 0
    )

    constant_penalty = (
        10 * constant_columns / total_columns
        if total_columns > 0 else 0
    )

    inconsistent_penalty = (
        20 * inconsistent_columns / total_columns
        if total_columns > 0 else 0
    )

    total_penalty = (
        missing_penalty
        + duplicate_penalty
        + constant_penalty
        + inconsistent_penalty
    )

    score = round(max(0, 100 - total_penalty), 2)

    return {
        "score": score,
        "grade": (
            "Excellent" if score >= 90
            else "Good" if score >= 75
            else "Fair" if score >= 50
            else "Poor"
        ),
        "penalties": {
            "missing_values": round(missing_penalty, 2),
            "duplicate_rows": round(duplicate_penalty, 2),
            "constant_columns": round(constant_penalty, 2),
            "inconsistent_data_types": round(
                inconsistent_penalty, 2
            ),
        },
    }


def profile_dataset(dataset: Dataset, db: Session):
    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found",
        )

    try:
        # Read dataset
        if dataset.file_format == "csv":
            df = pd.read_csv(file_path)

        elif dataset.file_format == "xlsx":
            df = pd.read_excel(file_path)

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported dataset format",
            )

        # Generate column profiles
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

            # Numeric statistics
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

        # Detect data quality issues
        quality_issues = detect_quality_issues(df)

        # Calculate data quality score
        quality_score = calculate_quality_score(
            quality_issues,
            len(df),
            len(df.columns),
        )

        # Prepare profile response
        profile_data = {
            "dataset_id": str(dataset.id),
            "filename": dataset.original_filename,
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "columns": column_profiles,
            "quality_issues": quality_issues,
            "data_quality": quality_score,
        }

        # Check existing profile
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
            existing_profile.quality_issues = quality_issues

        # Create new profile
        else:
            new_profile = DatasetProfile(
                dataset_id=dataset.id,
                total_rows=profile_data["total_rows"],
                total_columns=profile_data["total_columns"],
                duplicate_rows=profile_data["duplicate_rows"],
                column_profiles=column_profiles,
                quality_issues=quality_issues,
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


def get_saved_profile(db: Session, dataset: Dataset):
    profile = db.scalar(
        select(DatasetProfile).where(
            DatasetProfile.dataset_id == dataset.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Dataset profile not found. Run profiling first.",
        )

    quality_score = calculate_quality_score(
        profile.quality_issues,
        profile.total_rows,
        profile.total_columns,
    )

    return {
        "dataset_id": str(dataset.id),
        "filename": dataset.original_filename,
        "total_rows": profile.total_rows,
        "total_columns": profile.total_columns,
        "duplicate_rows": profile.duplicate_rows,
        "columns": profile.column_profiles,
        "quality_issues": profile.quality_issues,
        "data_quality": quality_score,
        "profiled_at": profile.profiled_at,
    }
