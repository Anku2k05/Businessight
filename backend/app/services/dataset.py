
from pathlib import Path

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.core.storage import UPLOAD_DIR


def get_organization_datasets(
    db: Session,
    organization_id,
):
    return db.scalars(
        select(Dataset)
        .where(Dataset.organization_id == organization_id)
        .order_by(Dataset.created_at.desc())
    ).all()


def get_dataset_by_id(
    db: Session,
    organization_id,
    dataset_id,
):
    dataset = db.scalar(
        select(Dataset).where(
            Dataset.id == dataset_id,
            Dataset.organization_id == organization_id,
        )
    )

    if not dataset:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found",
        )

    return dataset


def preview_dataset(dataset: Dataset, limit: int = 10):
    file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found",
        )

    try:
        if dataset.file_format == "csv":
            df = pd.read_csv(file_path, nrows=limit)
        elif dataset.file_format == "xlsx":
            df = pd.read_excel(file_path).head(limit)
        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported dataset format",
            )

        df = df.astype(object).where(pd.notna(df), None)

        return {
            "dataset_id": str(dataset.id),
            "filename": dataset.original_filename,
            "columns": df.columns.tolist(),
            "rows": df.to_dict(orient="records"),
            "preview_rows": len(df),
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read dataset. Check whether the file is valid.",
        )
def delete_dataset_by_id(db: Session, organization_id, dataset_id):
    dataset = get_dataset_by_id(db, organization_id, dataset_id)

    file_path = Path(dataset.file_path).resolve()
    upload_dir = UPLOAD_DIR.resolve()

    if file_path.parent != upload_dir:
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset file path",
        )

    db.delete(dataset)
    db.commit()

    if file_path.exists():
        file_path.unlink()

    return True