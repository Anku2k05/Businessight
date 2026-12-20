from pathlib import Path
from uuid import uuid4

PROJECT_ROOT = Path(__file__).resolve().parents[3]

UPLOAD_DIR = PROJECT_ROOT / "storage" / "datasets"
CLEANED_DIR = UPLOAD_DIR / "cleaned"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CLEANED_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


def generate_stored_filename(original_filename: str) -> str:
    extension = Path(original_filename).suffix.lower()
    return f"{uuid4().hex}{extension}"


def generate_cleaned_filename(original_filename: str) -> str:
    extension = Path(original_filename).suffix.lower()
    return f"cleaned_{uuid4().hex}{extension}"