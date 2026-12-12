from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.database.connection import get_db
from app.models import Category, File, News, User
from app.schemas.news import MessageResponse, NewsCreate, NewsResponse, NewsStatus, NewsUpdate

router = APIRouter(prefix="/api/news", tags=["News"])
admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

Keyword = Annotated[str | None, Query(max_length=200)]
CategoryId = Annotated[int | None, Query(gt=0)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
SortBy = Literal["created_at", "title", "updated_at"]
SortOrder = Literal["asc", "desc"]
SORT_COLUMNS = {"created_at": News.created_at, "title": News.title, "updated_at": News.updated_at}


def find_news(db, *, status, keyword, category_id, sort_by, order, limit, offset):
    query = select(News)
    if status:
        query = query.where(News.status == status)
    if keyword and (term := keyword.strip()):
        query = query.where(or_(News.title.icontains(term, autoescape=True),
                                News.content.icontains(term, autoescape=True)))
    if category_id is not None:
        query = query.where(News.category_id == category_id)
    column = SORT_COLUMNS[sort_by]
    query = query.order_by(column.asc() if order == "asc" else column.desc(), News.id.desc())
    return db.scalars(query.offset(offset).limit(limit)).all()


@router.get("/", response_model=list[NewsResponse])
@router.get("/search", response_model=list[NewsResponse])
def public_news(
    keyword: Keyword = None, category_id: CategoryId = None, sort_by: SortBy = "created_at",
    order: SortOrder = "desc", limit: Limit = 20, offset: Offset = 0,
    db: Session = Depends(get_db),
):
    return find_news(db, status="published", keyword=keyword, category_id=category_id,
                     sort_by=sort_by, order=order, limit=limit, offset=offset)


@admin.get("/search", response_model=list[NewsResponse])
def admin_search(
    keyword: Keyword = None, category_id: CategoryId = None, status: NewsStatus | None = None,
    sort_by: SortBy = "created_at", order: SortOrder = "desc", limit: Limit = 20,
    offset: Offset = 0, db: Session = Depends(get_db),
):
    return find_news(db, status=status, keyword=keyword, category_id=category_id,
                     sort_by=sort_by, order=order, limit=limit, offset=offset)


router.include_router(admin)


def get_news_item(db, news_id):
    item = db.get(News, news_id)
    if item is None:
        raise HTTPException(404, "Không tìm thấy tin tức.")
    return item


@router.get("/{news_id}", response_model=NewsResponse)
def public_detail(news_id: int, db: Session = Depends(get_db)):
    item = get_news_item(db, news_id)
    if item.status != "published":
        raise HTTPException(404, "Không tìm thấy tin tức.")
    return item


def check_references(db, data):
    if "category_id" in data and db.get(Category, data["category_id"]) is None:
        raise HTTPException(404, "Danh mục không tồn tại.")
    if (file_id := data.get("thumbnail_file_id")) is not None and db.get(File, file_id) is None:
        raise HTTPException(404, "Ảnh đại diện không tồn tại.")


def save_news(db, item):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Danh mục hoặc ảnh đã thay đổi. Hãy tải lại và thử lại.") from exc
    db.refresh(item)
    return item


@router.post("/", response_model=NewsResponse, status_code=201)
def create_news(request: NewsCreate, db: Session = Depends(get_db), user: User = Depends(require_admin)):
    data = request.model_dump()
    check_references(db, data)
    item = News(**data, user_id=user.id)
    db.add(item)
    return save_news(db, item)


@router.put("/{news_id}", response_model=NewsResponse, dependencies=[Depends(require_admin)])
def update_news(news_id: int, request: NewsUpdate, db: Session = Depends(get_db)):
    item = get_news_item(db, news_id)
    changes = request.model_dump(exclude_unset=True)
    check_references(db, changes)
    for name, value in changes.items():
        setattr(item, name, value)
    return save_news(db, item)


@router.delete("/{news_id}", response_model=MessageResponse, dependencies=[Depends(require_admin)])
def delete_news(news_id: int, db: Session = Depends(get_db)):
    db.delete(get_news_item(db, news_id))
    db.commit()
    return MessageResponse(message="Đã xóa tin tức.")
