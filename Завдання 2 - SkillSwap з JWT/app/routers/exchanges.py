from datetime import date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import or_, select

from ..database import DbSession
from ..models import Exchange, ExchangeStatus, Skill, User
from ..schemas import ExchangeCreate, ExchangeRead, ExchangeStatusUpdate
from ..security import CurrentUser

router = APIRouter(prefix="/api/exchanges", tags=["exchanges"])

ALLOWED_TRANSITIONS = {
    ExchangeStatus.pending: {ExchangeStatus.accepted, ExchangeStatus.rejected, ExchangeStatus.cancelled},
    ExchangeStatus.accepted: {ExchangeStatus.completed, ExchangeStatus.cancelled},
}
PROVIDER_ONLY = {ExchangeStatus.accepted, ExchangeStatus.rejected}


@router.post("", response_model=ExchangeRead, status_code=status.HTTP_201_CREATED)
def create_exchange(payload: ExchangeCreate, current_user: CurrentUser, db: DbSession):
    if payload.provider_id == current_user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Не можна створити обмін із самим собою")
    if db.get(User, payload.provider_id) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Користувача не знайдено")

    offered = db.get(Skill, payload.offered_skill_id)
    requested = db.get(Skill, payload.requested_skill_id)
    if offered is None or requested is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Навичку не знайдено")
    if offered.owner_id != current_user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Запропонувати можна тільки свою навичку")
    if requested.owner_id != payload.provider_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Запитана навичка не належить виконавцю")

    exchange = Exchange(**payload.model_dump(), requester_id=current_user.id)
    db.add(exchange)
    db.commit()
    db.refresh(exchange)
    return exchange


@router.get("", response_model=list[ExchangeRead])
def list_exchanges(
    db: DbSession,
    current_user: CurrentUser,
    status_filter: ExchangeStatus | None = Query(None, alias="status"),
    user_id: int | None = Query(None, description="Учасник обміну (ініціатор або виконавець)"),
    from_date: date | None = Query(None, description="Створено з (YYYY-MM-DD)"),
    to_date: date | None = Query(None, description="Створено по (YYYY-MM-DD), включно"),
    sort: Literal["asc", "desc"] = Query("desc", description="Сортування за датою створення"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    if from_date and to_date and from_date > to_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "from_date не може бути пізніше за to_date")

    stmt = select(Exchange)
    if status_filter:
        stmt = stmt.where(Exchange.status == status_filter.value)
    if user_id is not None:
        stmt = stmt.where(or_(Exchange.requester_id == user_id, Exchange.provider_id == user_id))
    if from_date:
        stmt = stmt.where(Exchange.created_at >= datetime.combine(from_date, time.min))
    if to_date:
        stmt = stmt.where(Exchange.created_at < datetime.combine(to_date + timedelta(days=1), time.min))

    order = Exchange.created_at.asc() if sort == "asc" else Exchange.created_at.desc()
    stmt = stmt.order_by(order, Exchange.id).offset(skip).limit(limit)
    return db.scalars(stmt).all()


@router.get("/my", response_model=list[ExchangeRead])
def my_exchanges(current_user: CurrentUser, db: DbSession):
    stmt = (
        select(Exchange)
        .where(or_(Exchange.requester_id == current_user.id, Exchange.provider_id == current_user.id))
        .order_by(Exchange.created_at.desc())
    )
    return db.scalars(stmt).all()


@router.get("/{exchange_id}", response_model=ExchangeRead)
def get_exchange(exchange_id: int, current_user: CurrentUser, db: DbSession):
    exchange = db.get(Exchange, exchange_id)
    if exchange is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Обмін не знайдено")
    return exchange


@router.patch("/{exchange_id}/status", response_model=ExchangeRead)
def change_status(
    exchange_id: int, payload: ExchangeStatusUpdate, current_user: CurrentUser, db: DbSession
):
    exchange = db.get(Exchange, exchange_id)
    if exchange is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Обмін не знайдено")
    if current_user.id not in (exchange.requester_id, exchange.provider_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ви не берете участі в цьому обміні")
    if payload.status in PROVIDER_ONLY and current_user.id != exchange.provider_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Прийняти або відхилити обмін може тільки виконавець")

    current = ExchangeStatus(exchange.status)
    if payload.status not in ALLOWED_TRANSITIONS.get(current, set()):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Не можна змінити статус з '{current.value}' на '{payload.status.value}'",
        )
    exchange.status = payload.status.value
    db.commit()
    db.refresh(exchange)
    return exchange
