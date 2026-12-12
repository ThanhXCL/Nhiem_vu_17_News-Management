import logging
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File as UploadField, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import MAX_FILE_SIZE, UPLOAD_DIR
from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.models import File, News, User
from app.schemas.files import FileData, FileDeleteResponse, FileUploadResponse

router = APIRouter(prefix="/api/files", tags=["Files"])
logger = logging.getLogger(__name__)
IMAGE_TYPES = {
    "JPEG": ("image/jpeg", {".jpg", ".jpeg"}),
    "PNG": ("image/png", {".png"}),
    "WEBP": ("image/webp", {".webp"}),
}
MIME_TYPES = {mime for mime, _ in IMAGE_TYPES.values()}


def inspect_image(content, suffix, declared_mime):
    try:
        with Image.open(BytesIO(content)) as image:
            mime, suffixes = IMAGE_TYPES.get(image.format, (None, ()))
            if suffix not in suffixes or mime != declared_mime or image.width * image.height > 20_000_000:
                raise HTTPException(400, "Ảnh không khớp định dạng hoặc vượt giới hạn kích thước.")
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(400, "Không đọc được ảnh hợp lệ.") from exc
    return mime


def stored_path(name):
    path = UPLOAD_DIR / name
    if Path(name).name != name or path.is_symlink() or path.resolve().parent != UPLOAD_DIR:
        raise HTTPException(404, "Không tìm thấy tệp ảnh.")
    return path


@router.post("/upload", response_model=FileUploadResponse, status_code=201)
def upload_file(
    file: UploadFile = UploadField(...), db: Session = Depends(get_db), user: User = Depends(require_admin),
):
    name = Path((file.filename or "").replace("\\", "/")).name
    suffix = Path(name).suffix.lower()
    data = file.file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(413, f"Ảnh vượt giới hạn {MAX_FILE_SIZE} byte.")
    if not data or not 1 <= len(name) <= 255:
        raise HTTPException(400, "Tệp ảnh hoặc tên tệp không hợp lệ.")
    mime = inspect_image(data, suffix, file.content_type)
    path = UPLOAD_DIR / f"{uuid4().hex}{suffix}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as destination:
            destination.write(data)
    except FileExistsError as exc:
        raise HTTPException(409, "Tên lưu trữ bị trùng. Hãy thử lại.") from exc
    except OSError as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(500, "Không thể lưu ảnh.") from exc

    entry = File(original_name=name, stored_name=path.name, file_path=str(path), mime_type=mime,
                 size_bytes=len(data), uploaded_by=user.id)
    try:
        db.add(entry)
        db.flush()
        response = FileData.model_validate(entry)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        raise HTTPException(500, "Không thể lưu thông tin ảnh.") from exc
    return FileUploadResponse(message="Đã tải ảnh lên.", data=response)


@router.get("/{file_id}")
def public_thumbnail(file_id: int, db: Session = Depends(get_db)):
    asset = db.scalar(select(File).join(News, News.thumbnail_file_id == File.id).where(
        File.id == file_id, News.status == "published",
    ).limit(1))
    if asset is None or asset.mime_type not in MIME_TYPES:
        raise HTTPException(404, "Không tìm thấy ảnh công khai.")
    path = stored_path(asset.stored_name)
    if not path.is_file():
        raise HTTPException(404, "Không tìm thấy ảnh công khai.")
    return FileResponse(path, media_type=asset.mime_type, headers={"X-Content-Type-Options": "nosniff"})


@router.delete("/{file_id}", response_model=FileDeleteResponse, dependencies=[Depends(require_admin)])
def delete_file(file_id: int, db: Session = Depends(get_db)):
    asset = db.scalar(select(File).where(File.id == file_id).with_for_update())
    if asset is None:
        raise HTTPException(404, "Không tìm thấy ảnh.")
    if db.scalar(select(News.id).where(News.thumbnail_file_id == file_id).limit(1)) is not None:
        raise HTTPException(409, "Hãy gỡ ảnh khỏi các tin đang dùng trước khi xóa.")
    path = stored_path(asset.stored_name)
    quarantine = path.with_name(f".deleted-{uuid4().hex}")
    try:
        path.rename(quarantine)
        moved = True
    except FileNotFoundError:
        moved = False
    except OSError as exc:
        raise HTTPException(500, "Không thể di chuyển ảnh để xóa.") from exc

    try:
        db.delete(asset)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        if moved:
            quarantine.rename(path)
        raise HTTPException(500, "Không thể xóa thông tin ảnh.") from exc
    if moved:
        try:
            quarantine.unlink()
        except OSError:
            logger.exception("Cần dọn ảnh đã xóa khỏi DB tại %s", quarantine)
    return FileDeleteResponse(message="Đã xóa ảnh.", file_id=file_id)
