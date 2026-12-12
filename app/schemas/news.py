from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=255)]
Content = Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=100_000)]
ResourceId = Annotated[int, Field(gt=0)]
NewsStatus = Literal["draft", "published"]


class NewsCreate(BaseModel):
    title: Title
    content: Content
    category_id: ResourceId
    thumbnail_file_id: ResourceId | None = None
    status: NewsStatus = "draft"


class NewsUpdate(BaseModel):
    title: Title | None = None
    content: Content | None = None
    category_id: ResourceId | None = None
    thumbnail_file_id: ResourceId | None = None
    status: NewsStatus | None = None

    @model_validator(mode="after")
    def check_fields(self):
        for name in self.model_fields_set - {"thumbnail_file_id"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} không được để null.")
        return self


class NewsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    user_id: int
    category_id: int
    thumbnail_file_id: int | None
    status: NewsStatus
    created_at: datetime
    updated_at: datetime


class MessageResponse(BaseModel):
    status: Literal["success"] = "success"
    message: str
