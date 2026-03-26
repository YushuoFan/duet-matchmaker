"""User and profile models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    NON_BINARY = "non_binary"
    OTHER = "other"


class OnboardingStatus(str, Enum):
    NEW = "new"
    PROFILING = "profiling"
    PREFERENCES = "preferences"
    READY = "ready"
    PAUSED = "paused"


class UserProfile(BaseModel):
    """Rich user profile built through conversation."""

    bio: str = ""
    occupation: Optional[str] = None
    education: Optional[str] = None
    location_city: Optional[str] = None
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    interests: list[str] = Field(default_factory=list)
    values: list[str] = Field(default_factory=list)
    personality_traits: list[str] = Field(default_factory=list)
    lifestyle: dict[str, str] = Field(default_factory=dict)
    photos: list[str] = Field(default_factory=list)

    # AI-extracted signals from conversations
    communication_style: Optional[str] = None
    attachment_style: Optional[str] = None
    relationship_goals: Optional[str] = None
    emotional_depth_score: float = 0.0  # 0-1 how open/deep in conversation


class User(BaseModel):
    """Core user entity."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Basic info
    name: str
    date_of_birth: date
    gender: Gender
    email: str

    # State
    onboarding_status: OnboardingStatus = OnboardingStatus.NEW
    is_active: bool = True
    match_cycle_active: bool = False

    # Profile (built progressively through AI conversation)
    profile: UserProfile = Field(default_factory=UserProfile)

    @property
    def age(self) -> int:
        today = date.today()
        return (
            today.year
            - self.date_of_birth.year
            - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))
        )
