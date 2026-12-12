from pydantic import BaseModel, ConfigDict

from app.schemas.news import MessageResponse


class FileData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    stored_name: str
    mime_type: str
    size_bytes: int


class FileUploadResponse(MessageResponse):
    data: FileData


class FileDeleteResponse(MessageResponse):
    file_id: int
