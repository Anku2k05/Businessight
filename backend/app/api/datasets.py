
from pathlib import Path
from uuid import UUID
import pandas as pd

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.models.dataset import Dataset
from app.models.membership import Membership
from fastapi import Response
from app.schemas.dataset import DatasetResponse
from app.services.profiling import profile_dataset
from app.models.cleaning_recommendation import CleaningRecommendation
from app.services.cleaning import (
    generate_cleaning_recommendations,
    execute_approved_cleaning,
    preview_cleaned_dataset,
    get_cleaning_history,)

from app.core.storage import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    generate_stored_filename,
)
from app.services.dataset import (
    get_organization_datasets,
    get_dataset_by_id,
    preview_dataset,
    delete_dataset_by_id,
)
from app.services.profiling import (
    profile_dataset,
    get_saved_profile,
)

from app.schemas.cleaning import (
    CleaningReviewRequest,
    CleaningRecommendationResponse,
)

from app.services.cleaning import (
    generate_cleaning_recommendations,
    review_cleaning_recommendation,
)

router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/datasets",
    tags=["Datasets"],
)



@router.post(
    "",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dataset(
    organization_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("upload")),
):
    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and XLSX files are supported",
        )

    stored_filename = generate_stored_filename(file.filename)
    destination = UPLOAD_DIR / stored_filename

    file_size = 0

    try:
        with destination.open("wb") as output:
            while True:
                chunk = await file.read(1024 * 1024)

                if not chunk:
                    break

                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File size exceeds the 20 MB limit",
                    )

                output.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty",
            )

        # Calculate dataset dimensions
        try:
            if extension == ".csv":
                df = pd.read_csv(destination)
            else:
                df = pd.read_excel(destination)

            row_count = len(df)
            column_count = len(df.columns)

            if column_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded file contains no columns",
                )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="Invalid or unreadable dataset file",
            ) from exc

        dataset = Dataset(
            organization_id=organization_id,
            uploaded_by_id=membership.user_id,
            original_filename=Path(file.filename).name,
            stored_filename=stored_filename,
            file_path=str(destination.resolve()),
            file_format=extension.lstrip("."),
            file_size=file_size,
            row_count=row_count,
            column_count=column_count,
            status="uploaded",
        )

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        return dataset

    except Exception:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise

    finally:
        await file.close()


@router.get("", response_model=list[DatasetResponse])
def list_datasets(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    return get_organization_datasets(db, organization_id)


@router.get("/{dataset_id}/preview")
def get_dataset_preview(
    organization_id: UUID,
    dataset_id: UUID,
    limit: int = 10,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    if not 1 <= limit <= 100:
        raise HTTPException(
            status_code=400,
            detail="Preview limit must be between 1 and 100",
        )

    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return preview_dataset(dataset, limit)
@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(
        require_permission("manage_settings")
    ),
):
    delete_dataset_by_id(db, organization_id, dataset_id)
    return Response(status_code=204)


@router.get("/{dataset_id}/profile")
def get_dataset_profile(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return profile_dataset(dataset, db)

@router.get("/{dataset_id}/saved-profile")
def get_saved_dataset_profile(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return get_saved_profile(db, dataset)
@router.post("/{dataset_id}/cleaning-recommendations")
def create_cleaning_recommendations(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    recommendations = generate_cleaning_recommendations(
        db,
        dataset,
    )

    return {
        "dataset_id": str(dataset.id),
        "total_recommendations": len(recommendations),
        "recommendations": recommendations,
    }

@router.patch(
    "/{dataset_id}/cleaning-recommendations/{recommendation_id}",
    response_model=CleaningRecommendationResponse,
)
def review_recommendation(
    organization_id: UUID,
    dataset_id: UUID,
    recommendation_id: UUID,
    review_data: CleaningReviewRequest,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("run_pipeline")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    recommendation = review_cleaning_recommendation(
        db=db,
        dataset=dataset,
        recommendation_id=recommendation_id,
        decision=review_data.decision,
        user_id=membership.user_id,
    )

    return recommendation

@router.post("/{dataset_id}/cleaning-execute")
def execute_dataset_cleaning(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("run_pipeline")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    cleaned_dataset = execute_approved_cleaning(
        db=db,
        dataset=dataset,
        user_id=membership.user_id,
    )

    return {
        "message": "Dataset cleaned successfully.",
        "cleaned_dataset_id": str(cleaned_dataset.id),
        "original_dataset_id": str(cleaned_dataset.original_dataset_id),
        "filename": cleaned_dataset.stored_filename,
        "row_count": cleaned_dataset.row_count,
        "column_count": cleaned_dataset.column_count,
        "file_format": cleaned_dataset.file_format,
    }

@router.get("/{dataset_id}/cleaned/{cleaned_dataset_id}/preview")
def get_cleaned_dataset_preview(
    organization_id: UUID,
    dataset_id: UUID,
    cleaned_dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return preview_cleaned_dataset(
        db,
        dataset,
        cleaned_dataset_id,
    )

@router.get("/{dataset_id}/cleaning-history")
def get_dataset_cleaning_history(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return get_cleaning_history(db, dataset)