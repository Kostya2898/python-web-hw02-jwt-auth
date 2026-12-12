from fastapi import APIRouter, Query
from sqlalchemy import case, desc, distinct, func, select, union_all

from ..database import DbSession
from ..models import Exchange, ExchangeStatus, Skill, User
from ..schemas import ActiveUser, SuccessRate, TopSkill

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("/top-skills", response_model=list[TopSkill])
def top_skills(db: DbSession, limit: int = Query(10, ge=1, le=50)):
    involved = union_all(
        select(Exchange.offered_skill_id.label("skill_id")),
        select(Exchange.requested_skill_id.label("skill_id")),
    ).subquery()

    exchanges_count = func.count(involved.c.skill_id).label("exchanges_count")
    users_count = func.count(distinct(Skill.owner_id)).label("users_count")
    stmt = (
        select(Skill.name, exchanges_count, users_count)
        .outerjoin(involved, involved.c.skill_id == Skill.id)
        .group_by(Skill.name)
        .order_by(desc("exchanges_count"), desc("users_count"), Skill.name)
        .limit(limit)
    )
    return [TopSkill(**row._mapping) for row in db.execute(stmt)]


@router.get("/active-users", response_model=list[ActiveUser])
def active_users(db: DbSession, limit: int = Query(10, ge=1, le=50)):
    participants = union_all(
        select(Exchange.requester_id.label("user_id"), Exchange.status.label("status")),
        select(Exchange.provider_id.label("user_id"), Exchange.status.label("status")),
    ).subquery()

    exchanges_count = func.count(participants.c.user_id).label("exchanges_count")
    completed_count = func.count(
        case((participants.c.status == ExchangeStatus.completed.value, 1))
    ).label("completed_count")
    stmt = (
        select(User.id, User.username, User.full_name, exchanges_count, completed_count)
        .join(participants, participants.c.user_id == User.id)
        .group_by(User.id)
        .order_by(desc("exchanges_count"), desc("completed_count"), User.username)
        .limit(limit)
    )
    return [ActiveUser(**row._mapping) for row in db.execute(stmt)]


@router.get("/exchange-success-rate", response_model=SuccessRate)
def exchange_success_rate(db: DbSession):
    rows = db.execute(select(Exchange.status, func.count()).group_by(Exchange.status)).all()
    by_status = {item.value: 0 for item in ExchangeStatus}
    by_status.update({status: count for status, count in rows})

    total = sum(by_status.values())
    completed = by_status[ExchangeStatus.completed.value]
    rate = round(completed / total * 100, 2) if total else 0.0
    return SuccessRate(total=total, completed=completed, success_rate=rate, by_status=by_status)
