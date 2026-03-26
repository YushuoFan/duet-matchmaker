"""Tests for the FastAPI endpoints."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from duet.api.app import create_app
from duet.api.deps import get_repo, init_dependencies


@pytest.fixture(autouse=True)
def reset_deps():
    init_dependencies()
    yield


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestUserEndpoints:
    @pytest.mark.asyncio
    async def test_create_user(self, client):
        resp = await client.post("/api/users/", json={
            "name": "Alice",
            "email": "alice@test.com",
            "date_of_birth": "1995-06-15",
            "gender": "female",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Alice"
        assert data["email"] == "alice@test.com"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_duplicate_email(self, client):
        body = {
            "name": "Alice",
            "email": "alice@test.com",
            "date_of_birth": "1995-06-15",
            "gender": "female",
        }
        await client.post("/api/users/", json=body)
        resp = await client.post("/api/users/", json=body)
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_get_user(self, client):
        create_resp = await client.post("/api/users/", json={
            "name": "Bob",
            "email": "bob@test.com",
            "date_of_birth": "1993-03-20",
            "gender": "male",
        })
        user_id = create_resp.json()["id"]
        resp = await client.get(f"/api/users/{user_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Bob"

    @pytest.mark.asyncio
    async def test_get_nonexistent_user(self, client):
        resp = await client.get("/api/users/nonexistent")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_list_users(self, client):
        await client.post("/api/users/", json={
            "name": "User1", "email": "u1@test.com",
            "date_of_birth": "1990-01-01", "gender": "male",
        })
        await client.post("/api/users/", json={
            "name": "User2", "email": "u2@test.com",
            "date_of_birth": "1991-01-01", "gender": "female",
        })
        resp = await client.get("/api/users/")
        assert resp.status_code == 200
        assert len(resp.json()) == 2


class TestConversationEndpoints:
    @pytest.mark.asyncio
    async def test_send_first_message(self, client):
        create_resp = await client.post("/api/users/", json={
            "name": "Alice",
            "email": "alice@test.com",
            "date_of_birth": "1995-06-15",
            "gender": "female",
        })
        user_id = create_resp.json()["id"]

        resp = await client.post("/api/conversations/send", json={
            "user_id": user_id,
            "message": "Hello!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["agent_reply"]) > 0
        assert "conversation_id" in data

    @pytest.mark.asyncio
    async def test_multi_turn_conversation(self, client):
        create_resp = await client.post("/api/users/", json={
            "name": "Alice",
            "email": "alice@test.com",
            "date_of_birth": "1995-06-15",
            "gender": "female",
        })
        user_id = create_resp.json()["id"]

        r1 = await client.post("/api/conversations/send", json={
            "user_id": user_id, "message": "Hi there!",
        })
        conv_id = r1.json()["conversation_id"]

        r2 = await client.post("/api/conversations/send", json={
            "user_id": user_id, "message": "I'm a software engineer in SF",
        })
        assert r2.status_code == 200

        resp = await client.get(f"/api/conversations/{conv_id}")
        assert resp.status_code == 200
        assert resp.json()["message_count"] >= 4  # 2 user + 2 agent

    @pytest.mark.asyncio
    async def test_send_to_nonexistent_user(self, client):
        resp = await client.post("/api/conversations/send", json={
            "user_id": "fake", "message": "Hello!",
        })
        assert resp.status_code == 404


class TestMatchEndpoints:
    @pytest.mark.asyncio
    async def test_run_cycle_needs_users(self, client):
        resp = await client.post("/api/matches/run-cycle?cycle_number=1")
        assert resp.status_code == 400

    @pytest.mark.asyncio
    async def test_run_cycle_with_users(self, client):
        repo = get_repo()
        from datetime import date

        from duet.models.preferences import Preferences
        from duet.models.user import Gender, OnboardingStatus, User

        alice = User(
            name="Alice", email="a@t.com",
            date_of_birth=date(1995, 1, 1), gender=Gender.FEMALE,
            onboarding_status=OnboardingStatus.READY,
            match_cycle_active=True,
        )
        alice.profile.interests = ["hiking"]
        bob = User(
            name="Bob", email="b@t.com",
            date_of_birth=date(1993, 1, 1), gender=Gender.MALE,
            onboarding_status=OnboardingStatus.READY,
            match_cycle_active=True,
        )
        bob.profile.interests = ["hiking"]
        await repo.save_user(alice)
        await repo.save_user(bob)
        await repo.save_preferences(Preferences(user_id=alice.id))
        await repo.save_preferences(Preferences(user_id=bob.id))

        resp = await client.post("/api/matches/run-cycle?cycle_number=1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["matches_created"] == 1


class TestDateEndpoints:
    @pytest.mark.asyncio
    async def test_create_and_update_date_plan(self, client):
        repo = get_repo()
        from duet.models.match import Match
        match = Match(cycle_id="c1", user_a_id="u1", user_b_id="u2")
        await repo.save_match(match)

        resp = await client.post("/api/dates/", json={"match_id": match.id})
        assert resp.status_code == 201
        plan_id = resp.json()["id"]

        resp = await client.patch(f"/api/dates/{plan_id}", json={
            "venue_name": "Blue Bottle Coffee",
            "venue_category": "coffee_shop",
            "activity_description": "Coffee and a walk in the park",
        })
        assert resp.status_code == 200
        assert resp.json()["venue"]["name"] == "Blue Bottle Coffee"

    @pytest.mark.asyncio
    async def test_confirm_date(self, client):
        repo = get_repo()
        from duet.models.match import Match
        match = Match(cycle_id="c1", user_a_id="u1", user_b_id="u2")
        await repo.save_match(match)

        await client.post("/api/dates/", json={"match_id": match.id})
        plan = await repo.get_date_plan_for_match(match.id)

        resp = await client.post(f"/api/dates/{plan.id}/confirm", json={"user_id": "u1"})
        assert resp.status_code == 200
        assert resp.json()["user_a_confirmed"] is True

        resp = await client.post(f"/api/dates/{plan.id}/confirm", json={"user_id": "u2"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "confirmed"
