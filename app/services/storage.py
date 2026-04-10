import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile


class StorageError(RuntimeError):
    pass


def save_upload_file(upload: UploadFile, dest_dir: Path) -> Path:
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        suffix = Path(upload.filename).suffix if upload.filename else ""
        filename = f"{uuid4().hex}{suffix}"
        dest_path = dest_dir / filename

        with dest_path.open("wb") as buffer:
            shutil.copyfileobj(upload.file, buffer)

        return dest_path
    except Exception as exc:  # pragma: no cover - defensive
        raise StorageError("Failed to save uploaded file") from exc
