"""Shared test fixtures."""

from __future__ import annotations

from datetime import date

import pytest

from duet.db.repository import InMemoryRepository
from duet.models.preferences import AgeRange, DealBreaker, Preferences
from duet.models.user import Gender, User


def make_user(
    name: str = "Alice",
    email: str = "alice@example.com",
    dob: date = date(1995, 6, 15),
    gender: Gender = Gender.FEMALE,
    **profile_kwargs,
) -> User:
    user = User(name=name, email=email, date_of_birth=dob, gender=gender)
    for k, v in profile_kwargs.items():
        setattr(user.profile, k, v)
    return user


def make_prefs(
    user_id: str,
    gender_preference: list[Gender] | None = None,
    age_range: AgeRange | None = None,
    deal_breakers: list[DealBreaker] | None = None,
    desired_interests: list[str] | None = None,
    desired_values: list[str] | None = None,
    desired_personality: list[str] | None = None,
) -> Preferences:
    return Preferences(
        user_id=user_id,
        gender_preference=gender_preference or [],
        age_range=age_range or AgeRange(),
        deal_breakers=deal_breakers or [],
        desired_interests=desired_interests or [],
        desired_values=desired_values or [],
        desired_personality=desired_personality or [],
    )


@pytest.fixture
def alice() -> User:
    return make_user(
        name="Alice",
        email="alice@test.com",
        dob=date(1995, 6, 15),
        gender=Gender.FEMALE,
        interests=["hiking", "cooking", "reading", "yoga"],
        values=["honesty", "kindness", "growth"],
        personality_traits=["introverted", "creative", "empathetic"],
        lifestyle={"fitness": "active", "social": "small_groups", "diet": "vegetarian"},
        location_city="San Francisco",
        location_lat=37.7749,
        location_lng=-122.4194,
        occupation="Software Engineer",
    )


@pytest.fixture
def bob() -> User:
    return make_user(
        name="Bob",
        email="bob@test.com",
        dob=date(1993, 3, 20),
        gender=Gender.MALE,
        interests=["hiking", "photography", "cooking", "travel"],
        values=["honesty", "adventure", "growth"],
        personality_traits=["extroverted", "adventurous", "empathetic"],
        lifestyle={"fitness": "active", "social": "large_groups", "diet": "omnivore"},
        location_city="San Francisco",
        location_lat=37.7849,
        location_lng=-122.4094,
        occupation="Product Designer",
    )


@pytest.fixture
def carol() -> User:
    return make_user(
        name="Carol",
        email="carol@test.com",
        dob=date(1998, 11, 5),
        gender=Gender.FEMALE,
        interests=["gaming", "anime", "coding"],
        values=["independence", "logic"],
        personality_traits=["introverted", "analytical"],
        lifestyle={"fitness": "sedentary", "social": "online", "diet": "omnivore"},
        location_city="New York",
        location_lat=40.7128,
        location_lng=-74.0060,
        occupation="Data Scientist",
    )


@pytest.fixture
def alice_prefs(alice) -> Preferences:
    return make_prefs(
        user_id=alice.id,
        gender_preference=[Gender.MALE],
        age_range=AgeRange(min_age=25, max_age=35),
        desired_interests=["hiking", "travel", "cooking"],
        desired_values=["honesty", "growth"],
        desired_personality=["adventurous", "empathetic"],
    )


@pytest.fixture
def bob_prefs(bob) -> Preferences:
    return make_prefs(
        user_id=bob.id,
        gender_preference=[Gender.FEMALE],
        age_range=AgeRange(min_age=24, max_age=34),
        desired_interests=["hiking", "cooking", "yoga"],
        desired_values=["kindness", "growth"],
        desired_personality=["creative", "empathetic"],
    )


@pytest.fixture
def carol_prefs(carol) -> Preferences:
    return make_prefs(
        user_id=carol.id,
        gender_preference=[Gender.MALE],
        age_range=AgeRange(min_age=25, max_age=40),
        desired_interests=["gaming", "coding"],
        desired_values=["independence"],
    )


@pytest.fixture
def repo() -> InMemoryRepository:
    return InMemoryRepository()
