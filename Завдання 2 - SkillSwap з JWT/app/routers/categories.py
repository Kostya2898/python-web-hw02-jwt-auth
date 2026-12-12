from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from ..database import DbSession
from ..models import Category, Skill
from ..schemas import CategoryCreate, CategoryDetail, CategoryRead, CategoryUpdate
from ..security import CurrentUser

router = APIRouter(prefix="/api/categories", tags=["categories"])


def ensure_unique_name(db, name: str, exclude_id: int | None = None) -> None:
    stmt = select(Category).where(Category.name.ilike(name))
    if exclude_id is not None:
        stmt = stmt.where(Category.id != exclude_id)
    if db.scalar(stmt):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Категорія з такою назвою вже існує")


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, current_user: CurrentUser, db: DbSession):
    ensure_unique_name(db, payload.name)
    category = Category(**payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("", response_model=list[CategoryRead])
def list_categories(db: DbSession):
    return db.scalars(select(Category).order_by(Category.name)).all()


@router.get("/{category_id}", response_model=CategoryDetail)
def get_category(category_id: int, db: DbSession):
    category = db.scalar(
        select(Category).options(selectinload(Category.skills)).where(Category.id == category_id)
    )
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категорію не знайдено")
    return category


@router.put("/{category_id}", response_model=CategoryRead)
def update_category(category_id: int, payload: CategoryUpdate, current_user: CurrentUser, db: DbSession):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категорію не знайдено")
    data = payload.model_dump(exclude_unset=True)
    if data.get("name"):
        ensure_unique_name(db, data["name"], exclude_id=category_id)
    for field, value in data.items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, current_user: CurrentUser, db: DbSession):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Категорію не знайдено")
    db.execute(update(Skill).where(Skill.category_id == category_id).values(category_id=None))
    db.delete(category)
    db.commit()
