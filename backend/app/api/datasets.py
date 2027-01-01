
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session
from rq import Retry

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.models.dataset import Dataset
from app.models.membership import Membership
from app.models.cleaning_recommendation import CleaningRecommendation

from app.schemas.dataset import DatasetResponse
from app.schemas.cleaning import (
    CleaningReviewRequest,
    CleaningRecommendationResponse,
)

from app.core.storage import (
    UPLOAD_DIR,
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE,
    generate_stored_filename,
)
from app.core.queue import dataset_queue

from app.services.dataset import (
    get_organization_datasets,
    get_dataset_by_id,
    preview_dataset,
    delete_dataset_by_id,
)
from app.services.profiling import get_saved_profile
from app.services.cleaning import (
    generate_cleaning_recommendations,
    review_cleaning_recommendation,
    preview_cleaned_dataset,
    get_cleaning_history,
)

from app.workers.dataset_tasks import (
    profile_dataset_job,
    clean_dataset_job,
)


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/datasets",
    tags=["Datasets"],
)


# ---------------------------------------------------------
# Upload dataset and enqueue background profiling
# ---------------------------------------------------------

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
            detail="Only CSV and XLSX files are supported.",
        )

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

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
                        detail="File size exceeds the 20 MB limit.",
                    )

                output.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        dataset = Dataset(
            organization_id=organization_id,
            uploaded_by_id=membership.user_id,
            original_filename=Path(file.filename or "").name,
            stored_filename=stored_filename,
            file_path=str(destination.resolve()),
            file_format=extension.lstrip("."),
            file_size=file_size,
            row_count=None,
            column_count=None,
            status="uploaded",
        )

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

    except Exception:
        db.rollback()
        destination.unlink(missing_ok=True)
        raise

    finally:
        await file.close()

    try:
        dataset_queue.enqueue(
            profile_dataset_job,
            str(dataset.id),
            job_timeout=900,
            retry=Retry(
                max=3,
                interval=[10, 30, 60],
            ),
            job_id=f"profile-{dataset.id}",
        )

        dataset.status = "queued"
        db.commit()
        db.refresh(dataset)

    except Exception as exc:
        db.rollback()

        dataset.status = "failed"
        db.commit()

        raise HTTPException(
            status_code=503,
            detail=(
                "Dataset uploaded but background processing "
                "could not be queued. Check Redis and the worker."
            ),
        ) from exc

    return dataset


# ---------------------------------------------------------
# List datasets
# ---------------------------------------------------------

@router.get("", response_model=list[DatasetResponse])
def list_datasets(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("view")),
):
    return get_organization_datasets(
        db,
        organization_id,
    )


# ---------------------------------------------------------
# Dataset processing status
# ---------------------------------------------------------

@router.get("/{dataset_id}/processing-status")
def get_dataset_processing_status(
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

    return {
        "dataset_id": str(dataset.id),
        "status": dataset.status,
        "row_count": dataset.row_count,
        "column_count": dataset.column_count,
        "filename": dataset.original_filename,
    }


# ---------------------------------------------------------
# Dataset preview
# ---------------------------------------------------------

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
            detail="Preview limit must be between 1 and 100.",
        )

    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return preview_dataset(
        dataset,
        limit,
    )


# ---------------------------------------------------------
# Delete dataset
# ---------------------------------------------------------

@router.delete("/{dataset_id}", status_code=204)
def delete_dataset(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(
        require_permission("manage_settings")
    ),
):
    delete_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    return Response(status_code=204)


# ---------------------------------------------------------
# Retrieve saved dataset profile
# ---------------------------------------------------------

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

    if dataset.status != "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Dataset profiling is not complete yet. "
                f"Current status: {dataset.status}"
            ),
        )

    return get_saved_profile(
        db,
        dataset,
    )


# ---------------------------------------------------------
# Retrieve saved profile directly
# ---------------------------------------------------------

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

    return get_saved_profile(
        db,
        dataset,
    )


# ---------------------------------------------------------
# Generate cleaning recommendations
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# Approve or reject cleaning recommendation
# ---------------------------------------------------------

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
    membership: Membership = Depends(
        require_permission("run_pipeline")
    ),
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


# ---------------------------------------------------------
# Enqueue approved cleaning recommendations
# ---------------------------------------------------------

@router.post(
    "/{dataset_id}/cleaning-execute",
    status_code=status.HTTP_202_ACCEPTED,
)
def execute_dataset_cleaning(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership: Membership = Depends(
        require_permission("run_pipeline")
    ),
):
    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    if dataset.status in ("queued", "processing"):
        raise HTTPException(
            status_code=409,
            detail="Dataset already has a background job running.",
        )

    approved_recommendation = db.scalar(
        select(CleaningRecommendation.id).where(
            CleaningRecommendation.dataset_id == dataset.id,
            CleaningRecommendation.status == "approved",
        ).limit(1)
    )

    if not approved_recommendation:
        raise HTTPException(
            status_code=400,
            detail="No approved cleaning recommendations found.",
        )

    dataset.status = "queued"
    db.commit()

    try:
        job = dataset_queue.enqueue(
            clean_dataset_job,
            str(dataset.id),
            str(membership.user_id),
            job_timeout=900,
            retry=Retry(
                max=3,
                interval=[10, 30, 60],
            ),
            job_id=f"clean-{dataset.id}-{uuid4()}",
        )

    except Exception as exc:
        db.rollback()

        dataset.status = "failed"
        db.commit()

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to queue cleaning. "
                "Check Redis and the RQ worker."
            ),
        ) from exc

    return {
        "message": "Cleaning has been queued.",
        "dataset_id": str(dataset.id),
        "job_id": job.id,
        "status": "queued",
    }


# ---------------------------------------------------------
# Preview cleaned dataset
# ---------------------------------------------------------

@router.get(
    "/{dataset_id}/cleaned/{cleaned_dataset_id}/preview"
)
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


# ---------------------------------------------------------
# Cleaning history
# ---------------------------------------------------------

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

    return get_cleaning_history(
        db,
        dataset,
    )
