from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..database import DbSession
from ..models import Category, Skill, SkillLevel, User
from ..schemas import SkillCreate, SkillDetail, SkillRead, SkillUpdate
from ..security import CurrentUser

router = APIRouter(prefix="/api/skills", tags=["skills"])


def check_category(db, category_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Такої категорії не існує")


def get_own_skill(db, skill_id: int, user: User) -> Skill:
    skill = db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Навичку не знайдено")
    if skill.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Можна змінювати тільки свої навички")
    return skill


@router.post("", response_model=SkillRead, status_code=status.HTTP_201_CREATED)
def create_skill(payload: SkillCreate, current_user: CurrentUser, db: DbSession):
    check_category(db, payload.category_id)
    skill = Skill(**payload.model_dump(mode="json"), owner_id=current_user.id)
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


@router.get("", response_model=list[SkillRead])
def list_skills(
    db: DbSession,
    q: str | None = Query(None, description="Пошук за назвою"),
    level: SkillLevel | None = None,
    category_id: int | None = None,
    owner_id: int | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    stmt = select(Skill).order_by(Skill.name)
    if q:
        stmt = stmt.where(Skill.name.ilike(f"%{q}%"))
    if level:
        stmt = stmt.where(Skill.level == level.value)
    if category_id is not None:
        stmt = stmt.where(Skill.category_id == category_id)
    if owner_id is not None:
        stmt = stmt.where(Skill.owner_id == owner_id)
    return db.scalars(stmt.offset(skip).limit(limit)).all()


@router.get("/{skill_id}", response_model=SkillDetail)
def get_skill(skill_id: int, db: DbSession):
    skill = db.scalar(
        select(Skill)
        .options(selectinload(Skill.owner), selectinload(Skill.category))
        .where(Skill.id == skill_id)
    )
    if skill is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Навичку не знайдено")
    return skill


@router.patch("/{skill_id}", response_model=SkillRead)
def update_skill(skill_id: int, payload: SkillUpdate, current_user: CurrentUser, db: DbSession):
    skill = get_own_skill(db, skill_id, current_user)
    data = payload.model_dump(mode="json", exclude_unset=True)
    if "category_id" in data:
        check_category(db, data["category_id"])
    for field, value in data.items():
        setattr(skill, field, value)
    db.commit()
    db.refresh(skill)
    return skill


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_skill(skill_id: int, current_user: CurrentUser, db: DbSession):
    skill = get_own_skill(db, skill_id, current_user)
    db.delete(skill)
    db.commit()
