"""Tests for the matchmaker agent."""

from __future__ import annotations

from datetime import date

import pytest

from duet.agent.matchmaker import (
    AgentResponse,
    MatchmakerAgent,
    _signals_acceptance,
    _signals_decline,
)
from duet.api.deps import StubLLMClient
from duet.models.conversation import Conversation, ConversationPhase, MessageRole
from duet.models.match import CompatibilityBreakdown, Match, MatchStatus
from duet.models.user import Gender
from tests.conftest import make_user


@pytest.fixture
def agent():
    return MatchmakerAgent(llm=StubLLMClient())


@pytest.fixture
def alice_user():
    return make_user(
        name="Alice",
        email="alice@test.com",
        dob=date(1995, 6, 15),
        gender=Gender.FEMALE,
        interests=["hiking", "cooking"],
        occupation="Engineer",
    )


@pytest.fixture
def bob_user():
    return make_user(
        name="Bob",
        email="bob@test.com",
        dob=date(1993, 3, 20),
        gender=Gender.MALE,
        interests=["hiking", "photography"],
        occupation="Designer",
    )


class TestOnboardingIntro:
    @pytest.mark.asyncio
    async def test_first_message_gets_welcome(self, agent, alice_user):
        conv = Conversation(user_id=alice_user.id)
        result = await agent.respond(conv, alice_user, "Hi!")
        assert isinstance(result, AgentResponse)
        assert len(result.reply) > 0
        assert result.phase == ConversationPhase.ONBOARDING_INTRO

    @pytest.mark.asyncio
    async def test_second_message_advances_to_profile(self, agent, alice_user):
        conv = Conversation(user_id=alice_user.id)
        conv.add_message(MessageRole.USER, "Hi there")
        conv.add_message(MessageRole.AGENT, "Welcome!")
        result = await agent.respond(conv, alice_user, "I'm a software engineer")
        assert result.phase == ConversationPhase.ONBOARDING_PROFILE


class TestOnboardingProfile:
    @pytest.mark.asyncio
    async def test_profile_phase_responds(self, agent, alice_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.ONBOARDING_PROFILE,
        )
        result = await agent.respond(conv, alice_user, "I love hiking and cooking")
        assert len(result.reply) > 0

    @pytest.mark.asyncio
    async def test_profile_phase_advances_after_threshold(self, agent, alice_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.ONBOARDING_PROFILE,
        )
        for i in range(7):
            conv.add_message(MessageRole.USER, f"Message {i}")
            conv.add_message(MessageRole.AGENT, f"Response {i}")

        result = await agent.respond(conv, alice_user, "One more thing about me")
        assert result.phase == ConversationPhase.ONBOARDING_PREFERENCES


class TestMatchPresentation:
    @pytest.mark.asyncio
    async def test_presents_match(self, agent, alice_user, bob_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.MATCH_PRESENTATION,
        )
        match = Match(
            cycle_id="c1",
            user_a_id=alice_user.id,
            user_b_id=bob_user.id,
            status=MatchStatus.PENDING_A,
            compatibility=CompatibilityBreakdown(
                overall_score=0.82,
                highlights=["Both love hiking"],
            ),
        )
        result = await agent.respond(
            conv, alice_user, "Show me my match!",
            match=match, match_user=bob_user,
        )
        assert len(result.reply) > 0
        assert result.phase == ConversationPhase.MATCH_DELIBERATION

    @pytest.mark.asyncio
    async def test_no_match_available(self, agent, alice_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.MATCH_PRESENTATION,
        )
        result = await agent.respond(conv, alice_user, "Show me my match!")
        assert "working on" in result.reply.lower() or "hang tight" in result.reply.lower()


class TestMatchDeliberation:
    @pytest.mark.asyncio
    async def test_acceptance_advances_match(self, agent, alice_user, bob_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.MATCH_DELIBERATION,
        )
        match = Match(
            cycle_id="c1",
            user_a_id=alice_user.id,
            user_b_id=bob_user.id,
            status=MatchStatus.PENDING_A,
            compatibility=CompatibilityBreakdown(overall_score=0.8),
        )
        await agent.respond(
            conv, alice_user, "Yes, I'm interested!",
            match=match, match_user=bob_user,
        )
        assert match.status == MatchStatus.PENDING_B

    @pytest.mark.asyncio
    async def test_decline_ends_match(self, agent, alice_user, bob_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.MATCH_DELIBERATION,
        )
        match = Match(
            cycle_id="c1",
            user_a_id=alice_user.id,
            user_b_id=bob_user.id,
            status=MatchStatus.PENDING_A,
            compatibility=CompatibilityBreakdown(overall_score=0.6),
        )
        result = await agent.respond(
            conv, alice_user, "Not interested, pass",
            match=match, match_user=bob_user,
        )
        assert match.status == MatchStatus.DECLINED_A
        assert result.phase == ConversationPhase.IDLE


class TestDatePlanning:
    @pytest.mark.asyncio
    async def test_date_planning_responds(self, agent, alice_user, bob_user):
        conv = Conversation(
            user_id=alice_user.id,
            phase=ConversationPhase.DATE_PLANNING,
        )
        match = Match(
            cycle_id="c1",
            user_a_id=alice_user.id,
            user_b_id=bob_user.id,
            status=MatchStatus.MUTUAL,
        )
        result = await agent.respond(
            conv, alice_user, "Let's plan our date!",
            match=match, match_user=bob_user,
        )
        assert len(result.reply) > 0


class TestSignalDetection:
    def test_acceptance_signals(self):
        assert _signals_acceptance("yes, let's do it!")
        assert _signals_acceptance("I'm interested")
        assert _signals_acceptance("sounds good to me")
        assert not _signals_acceptance("tell me more about them")

    def test_decline_signals(self):
        assert _signals_decline("no thanks")
        assert _signals_decline("i'll pass on this one")
        assert _signals_decline("not interested")
        assert not _signals_decline("tell me more")
