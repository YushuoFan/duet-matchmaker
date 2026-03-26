"""Match and match-cycle models."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class MatchStatus(str, Enum):
    PROPOSED = "proposed"  # AI has selected a match, presenting to user A
    PENDING_A = "pending_a"  # Waiting for user A to accept/decline
    PENDING_B = "pending_b"  # User A accepted, now presenting to user B
    MUTUAL = "mutual"  # Both users accepted
    DECLINED_A = "declined_a"  # User A declined
    DECLINED_B = "declined_b"  # User B declined
    DATE_PLANNING = "date_planning"  # Both accepted, now planning a date
    DATE_CONFIRMED = "date_confirmed"  # Date is locked in
    COMPLETED = "completed"  # Date happened
    EXPIRED = "expired"  # Cycle ended without action


class MatchCycle(BaseModel):
    """A time-bounded matching cycle (e.g. one week)."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cycle_number: int
    started_at: datetime = Field(default_factory=datetime.utcnow)
    ends_at: datetime
    is_active: bool = True


class CompatibilityBreakdown(BaseModel):
    """Explains why two users were matched."""

    overall_score: float = 0.0  # 0.0 - 1.0
    interest_overlap: float = 0.0
    value_alignment: float = 0.0
    personality_compatibility: float = 0.0
    lifestyle_compatibility: float = 0.0
    location_proximity: float = 0.0
    highlights: list[str] = Field(default_factory=list)
    ai_reasoning: str = ""


class Match(BaseModel):
    """A proposed match between two users."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    cycle_id: str
    user_a_id: str
    user_b_id: str
    status: MatchStatus = MatchStatus.PROPOSED
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    compatibility: CompatibilityBreakdown = Field(default_factory=CompatibilityBreakdown)

    # Personalized pitch the AI creates for each user
    pitch_for_a: str = ""
    pitch_for_b: str = ""

    # Feedback if declined
    decline_reason_a: str = ""
    decline_reason_b: str = ""
