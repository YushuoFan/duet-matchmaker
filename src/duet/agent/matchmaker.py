"""Core matchmaker agent — the conversational AI state machine."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional, Protocol

from duet.agent.prompts import AgentPrompts
from duet.models.conversation import Conversation, ConversationPhase, MessageRole
from duet.models.match import Match, MatchStatus
from duet.models.user import OnboardingStatus, User

if TYPE_CHECKING:
    from duet.models.date_plan import DatePlan
    from duet.models.preferences import Preferences

logger = logging.getLogger(__name__)

PROFILE_TURN_THRESHOLD = 6
PREFERENCES_TURN_THRESHOLD = 4


class LLMClient(Protocol):
    """Interface for the underlying LLM."""

    async def chat(self, messages: list[dict[str, str]]) -> str: ...
    async def extract_json(self, prompt: str) -> dict: ...


class MatchmakerAgent:
    """
    Conversational matchmaker agent.

    Manages the full lifecycle:
      onboarding -> matching -> date planning -> feedback

    Each conversation phase has its own prompt template and transition logic.
    """

    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    # ── Public entry point ──────────────────────────────────────────

    async def respond(
        self,
        conversation: Conversation,
        user: User,
        user_message: str,
        *,
        match: Optional[Match] = None,
        match_user: Optional[User] = None,
        preferences: Optional["Preferences"] = None,
        date_plan: Optional["DatePlan"] = None,
    ) -> AgentResponse:
        """
        Process a user message and return the agent's response,
        along with any side-effects (profile updates, phase transitions, etc.).
        """
        conversation.add_message(MessageRole.USER, user_message)

        handler = self._phase_handlers.get(conversation.phase)
        if handler is None:
            raise ValueError(f"No handler for phase {conversation.phase}")

        result = await handler(
            self,
            conversation=conversation,
            user=user,
            match=match,
            match_user=match_user,
            preferences=preferences,
            date_plan=date_plan,
        )

        conversation.add_message(MessageRole.AGENT, result.reply)
        return result

    # ── Phase handlers ──────────────────────────────────────────────

    async def _handle_onboarding_intro(
        self, *, conversation: Conversation, user: User, **_kwargs
    ) -> "AgentResponse":
        system_prompt = AgentPrompts.ONBOARDING_INTRO.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
        )
        reply = await self._generate(system_prompt, conversation)

        should_advance = len(conversation.messages) >= 2
        if should_advance:
            conversation.phase = ConversationPhase.ONBOARDING_PROFILE
            user.onboarding_status = OnboardingStatus.PROFILING

        return AgentResponse(
            reply=reply,
            phase=conversation.phase,
            user_updates={"onboarding_status": user.onboarding_status} if should_advance else {},
        )

    async def _handle_onboarding_profile(
        self, *, conversation: Conversation, user: User, **_kwargs
    ) -> "AgentResponse":
        known = _format_known_data(user)
        system_prompt = AgentPrompts.ONBOARDING_PROFILE.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            user_age=user.age,
            known_data=known,
        )
        reply = await self._generate(system_prompt, conversation)

        user_turns = sum(1 for m in conversation.messages if m.role == MessageRole.USER)
        profile_updates = {}
        if user_turns >= PROFILE_TURN_THRESHOLD:
            profile_updates = await self._extract_profile(conversation)
            conversation.phase = ConversationPhase.ONBOARDING_PREFERENCES
            user.onboarding_status = OnboardingStatus.PREFERENCES

        return AgentResponse(
            reply=reply,
            phase=conversation.phase,
            profile_extractions=profile_updates,
            user_updates=(
                {"onboarding_status": user.onboarding_status}
                if user_turns >= PROFILE_TURN_THRESHOLD
                else {}
            ),
        )

    async def _handle_onboarding_preferences(
        self, *, conversation: Conversation, user: User, **_kwargs
    ) -> "AgentResponse":
        known = _format_known_data(user)
        system_prompt = AgentPrompts.ONBOARDING_PREFERENCES.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            known_data=known,
        )
        reply = await self._generate(system_prompt, conversation)

        pref_turns = sum(
            1
            for m in conversation.messages
            if m.role == MessageRole.USER
            and m.timestamp
            >= (
                next(
                    msg.timestamp
                    for msg in conversation.messages
                    if msg.metadata.get("phase_start") == "preferences"
                ),
                conversation.messages[0].timestamp,
            )[
                -1
            ]  # fallback to first message
        )

        preference_updates = {}
        if pref_turns >= PREFERENCES_TURN_THRESHOLD:
            preference_updates = await self._extract_preferences(conversation)
            conversation.phase = ConversationPhase.IDLE
            user.onboarding_status = OnboardingStatus.READY
            user.match_cycle_active = True

        return AgentResponse(
            reply=reply,
            phase=conversation.phase,
            preference_extractions=preference_updates,
            user_updates=(
                {
                    "onboarding_status": user.onboarding_status,
                    "match_cycle_active": True,
                }
                if pref_turns >= PREFERENCES_TURN_THRESHOLD
                else {}
            ),
        )

    async def _handle_match_presentation(
        self,
        *,
        conversation: Conversation,
        user: User,
        match: Optional[Match] = None,
        match_user: Optional[User] = None,
        **_kwargs,
    ) -> "AgentResponse":
        if not match or not match_user:
            return AgentResponse(
                reply="I'm still working on finding your perfect match. Hang tight!",
                phase=conversation.phase,
            )

        system_prompt = AgentPrompts.MATCH_PRESENTATION.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            match_name=match_user.name,
            compatibility=_format_compatibility(match),
            match_highlights=_format_profile_highlights(match_user),
        )
        reply = await self._generate(system_prompt, conversation)
        conversation.phase = ConversationPhase.MATCH_DELIBERATION

        return AgentResponse(reply=reply, phase=conversation.phase)

    async def _handle_match_deliberation(
        self,
        *,
        conversation: Conversation,
        user: User,
        match: Optional[Match] = None,
        match_user: Optional[User] = None,
        **_kwargs,
    ) -> "AgentResponse":
        if not match or not match_user:
            return AgentResponse(reply="Let me look into that.", phase=conversation.phase)

        system_prompt = AgentPrompts.MATCH_DELIBERATION.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            match_highlights=_format_profile_highlights(match_user),
            compatibility=_format_compatibility(match),
        )
        reply = await self._generate(system_prompt, conversation)

        last_user_msg = conversation.messages[-1].content.lower()
        match_updates: dict = {}

        if _signals_decline(last_user_msg):
            if match.status == MatchStatus.PENDING_A:
                match.status = MatchStatus.DECLINED_A
                match_updates["status"] = MatchStatus.DECLINED_A
            elif match.status == MatchStatus.PENDING_B:
                match.status = MatchStatus.DECLINED_B
                match_updates["status"] = MatchStatus.DECLINED_B
            conversation.phase = ConversationPhase.IDLE
        elif _signals_acceptance(last_user_msg):
            if match.status == MatchStatus.PENDING_A:
                match.status = MatchStatus.PENDING_B
                match_updates["status"] = MatchStatus.PENDING_B
            elif match.status == MatchStatus.PENDING_B:
                match.status = MatchStatus.MUTUAL
                match_updates["status"] = MatchStatus.MUTUAL
                conversation.phase = ConversationPhase.DATE_PLANNING

        return AgentResponse(
            reply=reply,
            phase=conversation.phase,
            match_updates=match_updates,
        )

    async def _handle_date_planning(
        self,
        *,
        conversation: Conversation,
        user: User,
        match: Optional[Match] = None,
        match_user: Optional[User] = None,
        date_plan: Optional["DatePlan"] = None,
        **_kwargs,
    ) -> "AgentResponse":
        if not match_user:
            return AgentResponse(
                reply="Let me get the details for your date planning.",
                phase=conversation.phase,
            )

        system_prompt = AgentPrompts.DATE_PLANNING.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            match_name=match_user.name,
            user_interests=", ".join(user.profile.interests) or "not specified",
            match_interests=", ".join(match_user.profile.interests) or "not specified",
            location=user.profile.location_city or "your area",
        )
        reply = await self._generate(system_prompt, conversation)

        return AgentResponse(reply=reply, phase=conversation.phase)

    async def _handle_post_date_feedback(
        self,
        *,
        conversation: Conversation,
        user: User,
        match_user: Optional[User] = None,
        **_kwargs,
    ) -> "AgentResponse":
        match_name = match_user.name if match_user else "your date"
        system_prompt = AgentPrompts.POST_DATE_FEEDBACK.format(
            system_identity=AgentPrompts.SYSTEM_IDENTITY,
            user_name=user.name,
            match_name=match_name,
        )
        reply = await self._generate(system_prompt, conversation)
        return AgentResponse(reply=reply, phase=conversation.phase)

    async def _handle_idle(
        self, *, conversation: Conversation, user: User, **_kwargs
    ) -> "AgentResponse":
        reply = await self._generate(
            f"{AgentPrompts.SYSTEM_IDENTITY}\n\n"
            f"{user.name} is checking in. They're in the match pool and waiting for "
            f"their next match. Be friendly, let them know you're working on it, "
            f"and ask if there's anything they'd like to update about their preferences.",
            conversation,
        )
        return AgentResponse(reply=reply, phase=conversation.phase)

    # ── Phase handler registry ──────────────────────────────────────

    _phase_handlers = {
        ConversationPhase.ONBOARDING_INTRO: _handle_onboarding_intro,
        ConversationPhase.ONBOARDING_PROFILE: _handle_onboarding_profile,
        ConversationPhase.ONBOARDING_PREFERENCES: _handle_onboarding_preferences,
        ConversationPhase.MATCH_PRESENTATION: _handle_match_presentation,
        ConversationPhase.MATCH_DELIBERATION: _handle_match_deliberation,
        ConversationPhase.DATE_PLANNING: _handle_date_planning,
        ConversationPhase.POST_DATE_FEEDBACK: _handle_post_date_feedback,
        ConversationPhase.IDLE: _handle_idle,
    }

    # ── Internal helpers ────────────────────────────────────────────

    async def _generate(self, system_prompt: str, conversation: Conversation) -> str:
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(conversation.to_chat_history())
        return await self.llm.chat(messages)

    async def _extract_profile(self, conversation: Conversation) -> dict:
        history_text = "\n".join(
            f"{m.role.value}: {m.content}" for m in conversation.messages
        )
        prompt = AgentPrompts.EXTRACT_PROFILE_DATA.format(conversation=history_text)
        try:
            return await self.llm.extract_json(prompt)
        except Exception:
            logger.warning("Failed to extract profile data", exc_info=True)
            return {}

    async def _extract_preferences(self, conversation: Conversation) -> dict:
        history_text = "\n".join(
            f"{m.role.value}: {m.content}" for m in conversation.messages
        )
        prompt = AgentPrompts.EXTRACT_PREFERENCES.format(conversation=history_text)
        try:
            return await self.llm.extract_json(prompt)
        except Exception:
            logger.warning("Failed to extract preferences", exc_info=True)
            return {}


class AgentResponse:
    """Encapsulates the agent's reply plus any side-effects."""

    def __init__(
        self,
        reply: str,
        phase: ConversationPhase,
        user_updates: Optional[dict] = None,
        profile_extractions: Optional[dict] = None,
        preference_extractions: Optional[dict] = None,
        match_updates: Optional[dict] = None,
    ):
        self.reply = reply
        self.phase = phase
        self.user_updates = user_updates or {}
        self.profile_extractions = profile_extractions or {}
        self.preference_extractions = preference_extractions or {}
        self.match_updates = match_updates or {}


# ── Utility functions ───────────────────────────────────────────────


def _format_known_data(user: User) -> str:
    parts = []
    p = user.profile
    if p.occupation:
        parts.append(f"Occupation: {p.occupation}")
    if p.interests:
        parts.append(f"Interests: {', '.join(p.interests)}")
    if p.values:
        parts.append(f"Values: {', '.join(p.values)}")
    if p.personality_traits:
        parts.append(f"Personality: {', '.join(p.personality_traits)}")
    if p.lifestyle:
        lifestyle_str = ", ".join(f"{k}: {v}" for k, v in p.lifestyle.items())
        parts.append(f"Lifestyle: {lifestyle_str}")
    if p.relationship_goals:
        parts.append(f"Relationship goals: {p.relationship_goals}")
    return "\n".join(parts) if parts else "(No data collected yet)"


def _format_compatibility(match: Match) -> str:
    c = match.compatibility
    return (
        f"Overall: {c.overall_score:.0%}\n"
        f"Interest overlap: {c.interest_overlap:.0%}\n"
        f"Value alignment: {c.value_alignment:.0%}\n"
        f"Personality fit: {c.personality_compatibility:.0%}\n"
        f"Lifestyle fit: {c.lifestyle_compatibility:.0%}\n"
        f"Proximity: {c.location_proximity:.0%}\n"
        f"Highlights: {', '.join(c.highlights)}\n"
        f"Reasoning: {c.ai_reasoning}"
    )


def _format_profile_highlights(user: User) -> str:
    p = user.profile
    parts = [f"Name: {user.name}, Age: {user.age}"]
    if p.occupation:
        parts.append(f"Works as: {p.occupation}")
    if p.interests:
        parts.append(f"Into: {', '.join(p.interests)}")
    if p.bio:
        parts.append(f"Bio: {p.bio}")
    if p.personality_traits:
        parts.append(f"Personality: {', '.join(p.personality_traits)}")
    return "\n".join(parts)


def _signals_decline(text: str) -> bool:
    negative = {"not interested", "no thanks", "no thank you", "pass", "decline", "skip",
                "next", "not for me", "i'll pass", "not feeling it", "no way"}
    return any(n in text for n in negative)


def _signals_acceptance(text: str) -> bool:
    if _signals_decline(text):
        return False
    positive = {"yes", "sure", "interested", "let's do it", "i'm in", "absolutely", "sounds good",
                "love to", "down", "i'd like that", "match me", "go for it", "accept"}
    return any(p in text for p in positive)
