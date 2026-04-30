import json
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..schemas import ImageUploadResponse

router = APIRouter()

IMAGES_DIR = Path(__file__).resolve().parent.parent / "static" / "images"
BOOKS_DIR = Path(__file__).resolve().parent.parent.parent / "books"

# slug → images directory, populated lazily
_book_images_cache: dict[str, Path | None] = {}


def _find_book_images_dir(book_slug: str) -> Path | None:
    """Scan books/ to find the OEBPS/Images dir for a given book slug."""
    if not BOOKS_DIR.exists():
        return None
    for book_dir in BOOKS_DIR.iterdir():
        if not book_dir.is_dir():
            continue
        sm = book_dir / "source-map.json"
        if sm.exists():
            try:
                data = json.loads(sm.read_text(encoding="utf-8"))
            except Exception:
                continue
            if data.get("book_slug") == book_slug:
                for candidate in [
                    book_dir / "OEBPS" / "Images",
                    book_dir / "images" / "OEBPS",
                    book_dir / "OEBPS" / "OEBPS" / "Images",
                ]:
                    if candidate.exists():
                        return candidate
    return None


@router.get("/images/{book_slug}/{filename}")
async def get_book_image(book_slug: str, filename: str):
    if book_slug not in _book_images_cache:
        _book_images_cache[book_slug] = _find_book_images_dir(book_slug)
    images_dir = _book_images_cache[book_slug]
    if not images_dir:
        raise HTTPException(status_code=404, detail="Book images not found")
    file_path = images_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Image not found")
    return FileResponse(file_path)


@router.post("/images/upload", response_model=ImageUploadResponse)
async def upload_image(file: UploadFile = File(...)):
    ext = Path(file.filename or "file").suffix or ".bin"
    filename = f"{uuid.uuid4()}{ext}"
    dest = IMAGES_DIR / filename

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    with open(dest, "wb") as out:
        while chunk := await file.read(1024 * 1024):
            out.write(chunk)

    return {"url": f"/static/images/{filename}"}
