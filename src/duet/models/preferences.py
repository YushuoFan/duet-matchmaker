"""User preference and deal-breaker models."""

from __future__ import annotations

import uuid
from typing import Optional

from pydantic import BaseModel, Field

from duet.models.user import Gender


class AgeRange(BaseModel):
    min_age: int = 18
    max_age: int = 99


class DistanceRange(BaseModel):
    max_km: float = 50.0


class DealBreaker(BaseModel):
    """Hard constraints that immediately disqualify a candidate."""

    category: str  # e.g. "smoking", "children", "religion"
    value: str  # e.g. "no_smokers", "wants_children"
    description: str = ""


class Preferences(BaseModel):
    """User's match preferences — both explicit and AI-inferred."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str

    # Explicit filters
    gender_preference: list[Gender] = Field(default_factory=list)
    age_range: AgeRange = Field(default_factory=AgeRange)
    distance_range: DistanceRange = Field(default_factory=DistanceRange)

    # Hard no's
    deal_breakers: list[DealBreaker] = Field(default_factory=list)

    # Weighted soft preferences (AI-refined over time)
    # Keys are trait categories, values are importance weights 0.0-1.0
    trait_weights: dict[str, float] = Field(default_factory=dict)

    # Desired traits and values (AI-extracted from conversation)
    desired_interests: list[str] = Field(default_factory=list)
    desired_values: list[str] = Field(default_factory=list)
    desired_personality: list[str] = Field(default_factory=list)

    # What they've said they're looking for, in their own words
    ideal_partner_description: Optional[str] = None

    # AI-inferred preferences they may not have stated explicitly
    inferred_preferences: dict[str, str] = Field(default_factory=dict)
