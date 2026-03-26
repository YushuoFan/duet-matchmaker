"""User registration and profile endpoints."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from duet.api.deps import get_repo
from duet.models.preferences import Preferences
from duet.models.user import Gender, User

router = APIRouter()


class CreateUserRequest(BaseModel):
    name: str
    email: str
    date_of_birth: date
    gender: Gender


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    age: int
    gender: Gender
    onboarding_status: str
    is_active: bool
    profile: dict


@router.post("/", response_model=UserResponse, status_code=201)
async def create_user(req: CreateUserRequest):
    repo = get_repo()
    existing = await repo.get_user_by_email(req.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        name=req.name,
        email=req.email,
        date_of_birth=req.date_of_birth,
        gender=req.gender,
    )
    await repo.save_user(user)
    await repo.save_preferences(Preferences(user_id=user.id))

    return _to_response(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    repo = get_repo()
    user = await repo.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _to_response(user)


@router.get("/", response_model=list[UserResponse])
async def list_users():
    repo = get_repo()
    users = await repo.list_all_users()
    return [_to_response(u) for u in users]


def _to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        age=user.age,
        gender=user.gender,
        onboarding_status=user.onboarding_status.value,
        is_active=user.is_active,
        profile=user.profile.model_dump(),
    )
