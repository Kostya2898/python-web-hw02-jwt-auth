from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl

from .models import ExchangeStatus, SkillLevel

PHONE_PATTERN = r"^\+?\d{10,15}$"


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=8, max_length=64)
    full_name: str | None = Field(default=None, max_length=100)
    bio: str | None = None
    avatar_url: HttpUrl | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN, examples=["+380671234567"])
    location: str | None = Field(default=None, max_length=100, examples=["Київ"])


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    bio: str | None = None
    avatar_url: HttpUrl | None = None
    phone: str | None = Field(default=None, pattern=PHONE_PATTERN)
    location: str | None = Field(default=None, max_length=100)


class UserRead(ORMModel):
    id: int
    username: str
    email: str
    full_name: str | None
    bio: str | None
    avatar_url: str | None
    phone: str | None
    location: str | None
    created_at: datetime


class UserShort(ORMModel):
    id: int
    username: str
    avatar_url: str | None


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    description: str | None = None


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=60)
    description: str | None = None


class CategoryRead(ORMModel):
    id: int
    name: str
    description: str | None


class SkillCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    level: SkillLevel = SkillLevel.beginner
    category_id: int | None = None


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = None
    level: SkillLevel | None = None
    category_id: int | None = None


class SkillRead(ORMModel):
    id: int
    name: str
    description: str | None
    level: SkillLevel
    owner_id: int
    category_id: int | None
    created_at: datetime


class SkillDetail(SkillRead):
    owner: UserShort
    category: CategoryRead | None


class CategoryDetail(CategoryRead):
    skills: list[SkillRead]


class ExchangeCreate(BaseModel):
    provider_id: int
    offered_skill_id: int
    requested_skill_id: int
    message: str | None = Field(default=None, max_length=1000)


class ExchangeStatusUpdate(BaseModel):
    status: ExchangeStatus


class ExchangeRead(ORMModel):
    id: int
    requester_id: int
    provider_id: int
    offered_skill_id: int
    requested_skill_id: int
    status: ExchangeStatus
    message: str | None
    created_at: datetime
    updated_at: datetime


class TopSkill(BaseModel):
    name: str
    exchanges_count: int
    users_count: int


class ActiveUser(BaseModel):
    id: int
    username: str
    full_name: str | None
    exchanges_count: int
    completed_count: int


class SuccessRate(BaseModel):
    total: int
    completed: int
    success_rate: float
    by_status: dict[str, int]
