
import logging
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.dataset import Dataset
from app.models.cleaning_recommendation import CleaningRecommendation
from app.services.profiling import profile_dataset
from app.services.cleaning import execute_approved_cleaning

logger = logging.getLogger(__name__)


def profile_dataset_job(dataset_id: str):
    """
    Profile a dataset in the RQ worker using an independent DB session.
    """
    db = SessionLocal()

    try:
        dataset = db.scalar(
            select(Dataset).where(
                Dataset.id == UUID(dataset_id)
            )
        )

        if not dataset:
            logger.warning("Dataset %s no longer exists.", dataset_id)
            return

        if not Path(dataset.file_path).exists():
            dataset.status = "failed"
            db.commit()
            raise FileNotFoundError(
                f"Dataset file missing: {dataset.file_path}"
            )

        dataset.status = "processing"
        db.commit()

        profile_result = profile_dataset(dataset, db)

        dataset.row_count = profile_result["total_rows"]
        dataset.column_count = profile_result["total_columns"]
        dataset.status = "completed"

        db.commit()

        logger.info("Profiling completed for dataset %s", dataset_id)

    except Exception:
        db.rollback()

        dataset = db.scalar(
            select(Dataset).where(
                Dataset.id == UUID(dataset_id)
            )
        )

        if dataset:
            dataset.status = "failed"
            db.commit()

        logger.exception("Profiling failed for dataset %s", dataset_id)
        raise

    finally:
        db.close()


def clean_dataset_job(dataset_id: str, user_id: str):
    """
    Execute approved cleaning recommendations in the RQ worker.
    """
    db = SessionLocal()

    try:
        dataset = db.scalar(
            select(Dataset).where(
                Dataset.id == UUID(dataset_id)
            )
        )

        if not dataset:
            raise ValueError(f"Dataset {dataset_id} not found.")

        if dataset.status == "processing":
            raise ValueError(
                "Dataset is already processing another operation."
            )

        dataset.status = "processing"
        db.commit()

        cleaned_dataset = execute_approved_cleaning(
            db=db,
            dataset=dataset,
            user_id=UUID(user_id),
        )

        dataset.status = "completed"
        db.commit()

        logger.info(
            "Cleaning completed for dataset %s. Cleaned ID: %s",
            dataset_id,
            cleaned_dataset.id,
        )

        return {
            "dataset_id": str(dataset.id),
            "cleaned_dataset_id": str(cleaned_dataset.id),
            "status": "completed",
        }

    except Exception:
        db.rollback()

        dataset = db.scalar(
            select(Dataset).where(
                Dataset.id == UUID(dataset_id)
            )
        )

        if dataset:
            dataset.status = "failed"
            db.commit()

        logger.exception("Cleaning failed for dataset %s", dataset_id)
        raise

    finally:
        db.close()
