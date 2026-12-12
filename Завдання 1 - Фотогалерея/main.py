from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse

UPLOAD_DIR = Path(__file__).parent / "uploads"
MAX_SIZE = 5 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

ALLOWED_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
}
SIGNATURES = {
    ".jpg": b"\xff\xd8\xff",
    ".png": b"\x89PNG\r\n\x1a\n",
}
MEDIA_TYPES = {".jpg": "image/jpeg", ".png": "image/png"}

photos: dict[str, dict] = {}


def load_existing_photos() -> None:
    UPLOAD_DIR.mkdir(exist_ok=True)
    for path in UPLOAD_DIR.iterdir():
        if path.suffix in MEDIA_TYPES:
            stat = path.stat()
            photos[path.name] = {
                "filename": path.name,
                "original_name": path.name,
                "size": stat.st_size,
                "content_type": MEDIA_TYPES[path.suffix],
                "uploaded_at": datetime.fromtimestamp(stat.st_mtime),
            }


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_existing_photos()
    yield


app = FastAPI(title="Фотогалерея", lifespan=lifespan)


def photo_to_dict(request: Request, info: dict) -> dict:
    return {
        "filename": info["filename"],
        "original_name": info["original_name"],
        "url": str(request.url_for("get_photo", filename=info["filename"])),
        "size_kb": round(info["size"] / 1024, 1),
        "uploaded_at": info["uploaded_at"].isoformat(timespec="seconds"),
    }


@app.post("/photos/upload", status_code=status.HTTP_201_CREATED)
async def upload_photo(request: Request, file: UploadFile = File(...)):
    extension = ALLOWED_TYPES.get(file.content_type)
    original_suffix = Path(file.filename or "").suffix.lower()
    if extension is None or original_suffix not in {".jpg", ".jpeg", ".png"}:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Дозволені тільки JPEG та PNG")

    content = bytearray()
    while chunk := await file.read(CHUNK_SIZE):
        content.extend(chunk)
        if len(content) > MAX_SIZE:
            raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Файл більший за 5 MB")

    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Файл порожній")
    if not bytes(content).startswith(SIGNATURES[extension]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Вміст файлу не схожий на зображення")

    UPLOAD_DIR.mkdir(exist_ok=True)
    filename = f"{datetime.now():%Y%m%d%H%M%S}_{uuid4().hex[:12]}{extension}"
    (UPLOAD_DIR / filename).write_bytes(content)

    photos[filename] = {
        "filename": filename,
        "original_name": file.filename,
        "size": len(content),
        "content_type": file.content_type,
        "uploaded_at": datetime.now(),
    }
    return photo_to_dict(request, photos[filename])


@app.get("/photos/list")
def list_photos(request: Request):
    ordered = sorted(photos.values(), key=lambda item: item["uploaded_at"], reverse=True)
    return {
        "count": len(ordered),
        "photos": [photo_to_dict(request, info) for info in ordered],
    }


@app.get("/photos/{filename}", name="get_photo")
def get_photo(filename: str):
    info = photos.get(filename)
    path = UPLOAD_DIR / filename
    if info is None or not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Фото не знайдено")
    return FileResponse(path, media_type=info["content_type"])
