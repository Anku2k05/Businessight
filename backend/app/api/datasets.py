
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.models.dataset import Dataset
from app.models.membership import Membership
from fastapi import Response
from app.schemas.dataset import DatasetResponse
from app.services.profiling import profile_dataset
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

        dataset = Dataset(
            organization_id=organization_id,
            uploaded_by_id=membership.user_id,
            original_filename=Path(file.filename).name,
            stored_filename=stored_filename,
            file_path=str(destination.resolve()),
            file_format=extension.lstrip("."),
            file_size=file_size,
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
