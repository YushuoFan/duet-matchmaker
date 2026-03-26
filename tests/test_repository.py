"""Tests for the in-memory repository."""

from __future__ import annotations

import pytest

from duet.db.repository import InMemoryRepository
from duet.models.conversation import Conversation
from duet.models.date_plan import DatePlan
from duet.models.match import Match
from tests.conftest import make_user


@pytest.fixture
def repo():
    return InMemoryRepository()


class TestUserRepository:
    @pytest.mark.asyncio
    async def test_save_and_get_user(self, repo):
        user = make_user()
        saved = await repo.save_user(user)
        assert saved.id == user.id
        fetched = await repo.get_user(user.id)
        assert fetched is not None
        assert fetched.name == "Alice"

    @pytest.mark.asyncio
    async def test_get_nonexistent_user(self, repo):
        assert await repo.get_user("nonexistent") is None

    @pytest.mark.asyncio
    async def test_get_user_by_email(self, repo):
        user = make_user(email="test@example.com")
        await repo.save_user(user)
        found = await repo.get_user_by_email("test@example.com")
        assert found is not None
        assert found.id == user.id

    @pytest.mark.asyncio
    async def test_list_active_users(self, repo):
        u1 = make_user(name="A", email="a@x.com")
        u1.match_cycle_active = True
        u2 = make_user(name="B", email="b@x.com")
        u2.is_active = False
        await repo.save_user(u1)
        await repo.save_user(u2)
        active = await repo.list_active_users()
        assert len(active) == 1
        assert active[0].id == u1.id


class TestConversationRepository:
    @pytest.mark.asyncio
    async def test_save_and_get_conversation(self, repo):
        conv = Conversation(user_id="u1")
        await repo.save_conversation(conv)
        fetched = await repo.get_conversation(conv.id)
        assert fetched is not None
        assert fetched.user_id == "u1"

    @pytest.mark.asyncio
    async def test_get_active_conversation(self, repo):
        conv = Conversation(user_id="u1")
        await repo.save_conversation(conv)
        active = await repo.get_active_conversation("u1")
        assert active is not None
        assert active.id == conv.id

    @pytest.mark.asyncio
    async def test_no_active_conversation(self, repo):
        assert await repo.get_active_conversation("u1") is None


class TestMatchRepository:
    @pytest.mark.asyncio
    async def test_save_and_get_match(self, repo):
        match = Match(cycle_id="c1", user_a_id="u1", user_b_id="u2")
        await repo.save_match(match)
        fetched = await repo.get_match(match.id)
        assert fetched is not None
        assert fetched.user_a_id == "u1"

    @pytest.mark.asyncio
    async def test_get_user_matches(self, repo):
        m1 = Match(cycle_id="c1", user_a_id="u1", user_b_id="u2")
        m2 = Match(cycle_id="c1", user_a_id="u3", user_b_id="u1")
        await repo.save_match(m1)
        await repo.save_match(m2)
        matches = await repo.get_user_matches("u1")
        assert len(matches) == 2

    @pytest.mark.asyncio
    async def test_match_history_tracking(self, repo):
        m = Match(cycle_id="c1", user_a_id="u1", user_b_id="u2")
        await repo.save_match(m)
        history = await repo.get_match_history()
        assert "u2" in history["u1"]
        assert "u1" in history["u2"]


class TestDatePlanRepository:
    @pytest.mark.asyncio
    async def test_save_and_get_date_plan(self, repo):
        plan = DatePlan(match_id="m1")
        await repo.save_date_plan(plan)
        fetched = await repo.get_date_plan(plan.id)
        assert fetched is not None
        assert fetched.match_id == "m1"

    @pytest.mark.asyncio
    async def test_get_date_plan_for_match(self, repo):
        plan = DatePlan(match_id="m1")
        await repo.save_date_plan(plan)
        fetched = await repo.get_date_plan_for_match("m1")
        assert fetched is not None
        assert fetched.id == plan.id
