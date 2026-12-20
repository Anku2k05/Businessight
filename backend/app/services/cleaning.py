
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
import pandas as pd

from app.models.dataset import Dataset
from app.models.dataset_profile import DatasetProfile
from app.models.cleaning_recommendation import CleaningRecommendation
from pathlib import Path

from app.models.cleaned_dataset import CleanedDataset
from app.core.storage import CLEANED_DIR, generate_cleaned_filename
from app.services.cleaning_executor import apply_cleaning_recommendations

def build_recommendations(profile: DatasetProfile):
    recommendations = []

    column_types = {
        column["column_name"]: column["data_type"]
        for column in profile.column_profiles
    }

    for issue in profile.quality_issues:
        issue_type = issue["issue"]
        column_name = issue["column"]
        issue_count = issue["count"]

        # 1. Missing values
        if issue_type == "missing_values":
            data_type = column_types.get(column_name, "")

            if data_type in (
                "int64",
                "int32",
                "float64",
                "float32",
            ):
                action = "fill_missing_median"
                parameters = {"strategy": "median"}
                description = (
                    f"Fill {issue_count} missing values in "
                    f"'{column_name}' using the column median."
                )
            else:
                action = "fill_missing_mode"
                parameters = {"strategy": "mode"}
                description = (
                    f"Fill {issue_count} missing values in "
                    f"'{column_name}' using the most frequent value."
                )

            recommendations.append({
                "column_name": column_name,
                "issue_type": issue_type,
                "action": action,
                "description": description,
                "issue_count": issue_count,
                "parameters": parameters,
            })

        # 2. Duplicate rows
        elif issue_type == "duplicate_rows":
            recommendations.append({
                "column_name": None,
                "issue_type": issue_type,
                "action": "remove_duplicate_rows",
                "description": (
                    f"Remove {issue_count} duplicate rows "
                    "while preserving the first occurrence."
                ),
                "issue_count": issue_count,
                "parameters": {"keep": "first"},
            })

        # 3. Constant columns
        elif issue_type == "constant_column":
            recommendations.append({
                "column_name": column_name,
                "issue_type": issue_type,
                "action": "review_constant_column",
                "description": (
                    f"Review '{column_name}' because it contains "
                    "only one unique value. Consider removing it."
                ),
                "issue_count": issue_count,
                "parameters": {},
            })

        # 4. Inconsistent data types
        elif issue_type == "inconsistent_data_types":
            recommendations.append({
                "column_name": column_name,
                "issue_type": issue_type,
                "action": "review_data_type",
                "description": (
                    f"Review '{column_name}' because it contains "
                    "multiple Python data types."
                ),
                "issue_count": issue_count,
                "parameters": {},
            })

    return recommendations


def generate_cleaning_recommendations(
    db: Session,
    dataset: Dataset,
):
    profile = db.scalar(
        select(DatasetProfile).where(
            DatasetProfile.dataset_id == dataset.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Run dataset profiling before generating recommendations.",
        )

    proposed_recommendations = build_recommendations(profile)

    existing_recommendations = db.scalars(
        select(CleaningRecommendation).where(
            CleaningRecommendation.dataset_id == dataset.id
        )
    ).all()

    # Avoid duplicate recommendations
    existing_keys = {
        (
            item.column_name,
            item.issue_type,
            item.action,
        )
        for item in existing_recommendations
    }

    new_recommendations = []

    try:
        for item in proposed_recommendations:
            key = (
                item["column_name"],
                item["issue_type"],
                item["action"],
            )

            if key in existing_keys:
                continue

            recommendation = CleaningRecommendation(
                dataset_id=dataset.id,
                column_name=item["column_name"],
                issue_type=item["issue_type"],
                action=item["action"],
                description=item["description"],
                issue_count=item["issue_count"],
                parameters=item["parameters"],
                status="pending",
            )

            db.add(recommendation)
            new_recommendations.append(recommendation)

            existing_keys.add(key)

        db.commit()

        for item in new_recommendations:
            db.refresh(item)

        return new_recommendations

    except Exception:
        db.rollback()
        raise
def review_cleaning_recommendation(
    db: Session,
    dataset: Dataset,
    recommendation_id,
    decision: str,
    user_id,
):
    recommendation = db.scalar(
        select(CleaningRecommendation).where(
            CleaningRecommendation.id == recommendation_id,
            CleaningRecommendation.dataset_id == dataset.id,
        )
    )

    if not recommendation:
        raise HTTPException(
            status_code=404,
            detail="Cleaning recommendation not found.",
        )

    if recommendation.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="This recommendation has already been reviewed.",
        )

    if decision not in ("approved", "rejected"):
        raise HTTPException(
            status_code=400,
            detail="Decision must be 'approved' or 'rejected'.",
        )

    recommendation.status = decision
    recommendation.reviewed_by_id = user_id
    recommendation.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(recommendation)

    return recommendation

def execute_approved_cleaning(
    db: Session,
    dataset: Dataset,
    user_id,
):
    # Fetch approved recommendations that haven't been applied
    recommendations = db.scalars(
    select(CleaningRecommendation).where(
        CleaningRecommendation.dataset_id == dataset.id,
        CleaningRecommendation.status == "approved",
    )
).all()

    if not recommendations:
        raise HTTPException(
            status_code=400,
            detail="No unapplied approved recommendations found.",
        )

    # Read the original dataset
    original_path = Path(dataset.file_path)

    if not original_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Original dataset file not found.",
        )

    try:
        if dataset.file_format == "csv":
            df = pd.read_csv(original_path)

        elif dataset.file_format == "xlsx":
            df = pd.read_excel(original_path)

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported dataset format.",
            )

        # Apply approved transformations
        cleaned_df, applied_recommendations = (
            apply_cleaning_recommendations(
                df,
                recommendations,
            )
        )

        if not applied_recommendations:
            raise HTTPException(
                status_code=400,
                detail="No executable cleaning recommendations found.",
            )

        # Generate a separate cleaned file
        CLEANED_DIR.mkdir(parents=True, exist_ok=True)

        stored_filename = generate_cleaned_filename(
            dataset.original_filename
        )

        cleaned_path = CLEANED_DIR / stored_filename

        if dataset.file_format == "csv":
            cleaned_df.to_csv(cleaned_path, index=False)
        else:
            cleaned_df.to_excel(cleaned_path, index=False)

        # Create cleaned dataset record
        cleaned_dataset = CleanedDataset(
            original_dataset_id=dataset.id,
            created_by_id=user_id,
            stored_filename=stored_filename,
            file_path=str(cleaned_path),
            file_format=dataset.file_format,
            row_count=len(cleaned_df),
            column_count=len(cleaned_df.columns),
        )

        db.add(cleaned_dataset)

        # Record successful execution
        applied_at = datetime.now(timezone.utc)

        for recommendation in applied_recommendations:
            recommendation.applied_at = applied_at

        db.commit()
        db.refresh(cleaned_dataset)

        return cleaned_dataset

    except Exception:
        db.rollback()

        if "cleaned_path" in locals() and cleaned_path.exists():
            cleaned_path.unlink()

        raise
def preview_cleaned_dataset(
    db: Session,
    dataset: Dataset,
    cleaned_dataset_id,
    limit: int = 10,
):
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

    original_path = Path(dataset.file_path).resolve()
    cleaned_path = Path(cleaned_dataset.file_path).resolve()
    cleaned_dir = CLEANED_DIR.resolve()

    if not original_path.exists() or not cleaned_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found.",
        )

    if cleaned_path.parent != cleaned_dir:
        raise HTTPException(
            status_code=400,
            detail="Invalid cleaned dataset file path.",
        )

    try:
        if dataset.file_format == "csv":
            original_df = pd.read_csv(original_path, nrows=limit)
            cleaned_df = pd.read_csv(cleaned_path, nrows=limit)

        elif dataset.file_format == "xlsx":
            original_df = pd.read_excel(original_path).head(limit)
            cleaned_df = pd.read_excel(cleaned_path).head(limit)

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported dataset format.",
            )

        original_df = original_df.astype(object).where(
            pd.notna(original_df), None
        )

        cleaned_df = cleaned_df.astype(object).where(
            pd.notna(cleaned_df), None
        )

        return {
            "original_dataset_id": str(dataset.id),
            "cleaned_dataset_id": str(cleaned_dataset.id),
            "original": {
                "columns": original_df.columns.tolist(),
                "rows": original_df.to_dict(orient="records"),
                "total_rows": dataset.row_count,
            },
            "cleaned": {
                "columns": cleaned_df.columns.tolist(),
                "rows": cleaned_df.to_dict(orient="records"),
                "total_rows": cleaned_dataset.row_count,
            },
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to preview dataset.",
        )

def get_cleaning_history(
    db: Session,
    dataset: Dataset,
):
    cleaned_datasets = db.scalars(
        select(CleanedDataset)
        .where(
            CleanedDataset.original_dataset_id == dataset.id
        )
        .order_by(CleanedDataset.created_at.desc())
    ).all()

    return [
        {
            "cleaned_dataset_id": item.id,
            "original_dataset_id": item.original_dataset_id,
            "filename": item.stored_filename,
            "file_format": item.file_format,
            "row_count": item.row_count,
            "column_count": item.column_count,
            "created_at": item.created_at,
            "created_by_id": item.created_by_id,
        }
        for item in cleaned_datasets
    ]