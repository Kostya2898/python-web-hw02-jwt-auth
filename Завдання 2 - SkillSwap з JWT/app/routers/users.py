from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from ..database import DbSession
from ..models import Skill, User
from ..schemas import SkillRead, UserRead, UserUpdate
from ..security import CurrentUser

router = APIRouter(prefix="/api/users", tags=["users"])


def get_user_or_404(db, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Користувача не знайдено")
    return user


@router.get("", response_model=list[UserRead])
def list_users(
    db: DbSession,
    location: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    stmt = select(User).order_by(User.id)
    if location:
        stmt = stmt.where(User.location.ilike(f"%{location}%"))
    return db.scalars(stmt.offset(skip).limit(limit)).all()


@router.patch("/me", response_model=UserRead)
def update_me(payload: UserUpdate, current_user: CurrentUser, db: DbSession):
    for field, value in payload.model_dump(mode="json", exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(current_user: CurrentUser, db: DbSession):
    db.delete(current_user)
    db.commit()


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: int, db: DbSession):
    return get_user_or_404(db, user_id)


@router.get("/{user_id}/skills", response_model=list[SkillRead])
def user_skills(user_id: int, db: DbSession):
    get_user_or_404(db, user_id)
    return db.scalars(select(Skill).where(Skill.owner_id == user_id).order_by(Skill.name)).all()
