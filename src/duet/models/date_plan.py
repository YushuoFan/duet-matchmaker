"""Date planning models."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DateStatus(str, Enum):
    PLANNING = "planning"
    PROPOSED = "proposed"  # AI proposed a plan, waiting for both to confirm
    CONFIRMED_A = "confirmed_a"
    CONFIRMED_B = "confirmed_b"
    CONFIRMED = "confirmed"  # Both confirmed
    CANCELLED = "cancelled"
    COMPLETED = "completed"


class Venue(BaseModel):
    """A suggested date venue."""

    name: str
    category: str  # e.g. "coffee_shop", "restaurant", "park", "museum"
    address: Optional[str] = None
    neighborhood: Optional[str] = None
    vibe: Optional[str] = None  # e.g. "cozy", "lively", "intimate"
    price_range: Optional[str] = None  # "$", "$$", "$$$"


class DatePlan(BaseModel):
    """A concrete date plan negotiated by the AI for both parties."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    match_id: str
    status: DateStatus = DateStatus.PLANNING
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # The plan itself
    venue: Optional[Venue] = None
    proposed_datetime: Optional[datetime] = None
    activity_description: str = ""
    ai_suggestion_reasoning: str = ""

    # Negotiation tracking
    user_a_available_times: list[str] = Field(default_factory=list)
    user_b_available_times: list[str] = Field(default_factory=list)
    user_a_venue_preferences: list[str] = Field(default_factory=list)
    user_b_venue_preferences: list[str] = Field(default_factory=list)

    # Confirmation
    user_a_confirmed: bool = False
    user_b_confirmed: bool = False
