"""In-memory repository for development and testing."""

from __future__ import annotations

from typing import Optional

from duet.models.conversation import Conversation
from duet.models.date_plan import DatePlan
from duet.models.match import Match, MatchCycle
from duet.models.preferences import Preferences
from duet.models.user import User


class InMemoryRepository:
    """
    Simple in-memory data store.

    Suitable for development, testing, and demonstrating the system.
    Production would swap this for a SQLAlchemy-backed implementation.
    """

    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._preferences: dict[str, Preferences] = {}  # keyed by user_id
        self._conversations: dict[str, Conversation] = {}  # keyed by conversation id
        self._user_conversations: dict[str, list[str]] = {}  # user_id -> [conv_ids]
        self._matches: dict[str, Match] = {}
        self._cycles: dict[str, MatchCycle] = {}
        self._date_plans: dict[str, DatePlan] = {}
        self._match_history: dict[str, set[str]] = {}  # user_id -> {matched_user_ids}

    # ── Users ───────────────────────────────────────────────────────

    async def save_user(self, user: User) -> User:
        self._users[user.id] = user
        return user

    async def get_user(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    async def get_user_by_email(self, email: str) -> Optional[User]:
        for u in self._users.values():
            if u.email == email:
                return u
        return None

    async def list_active_users(self) -> list[User]:
        return [u for u in self._users.values() if u.is_active and u.match_cycle_active]

    async def list_all_users(self) -> list[User]:
        return list(self._users.values())

    # ── Preferences ─────────────────────────────────────────────────

    async def save_preferences(self, prefs: Preferences) -> Preferences:
        self._preferences[prefs.user_id] = prefs
        return prefs

    async def get_preferences(self, user_id: str) -> Optional[Preferences]:
        return self._preferences.get(user_id)

    # ── Conversations ───────────────────────────────────────────────

    async def save_conversation(self, conv: Conversation) -> Conversation:
        self._conversations[conv.id] = conv
        if conv.user_id not in self._user_conversations:
            self._user_conversations[conv.user_id] = []
        if conv.id not in self._user_conversations[conv.user_id]:
            self._user_conversations[conv.user_id].append(conv.id)
        return conv

    async def get_conversation(self, conv_id: str) -> Optional[Conversation]:
        return self._conversations.get(conv_id)

    async def get_active_conversation(self, user_id: str) -> Optional[Conversation]:
        conv_ids = self._user_conversations.get(user_id, [])
        for cid in reversed(conv_ids):
            conv = self._conversations.get(cid)
            if conv:
                return conv
        return None

    # ── Matches ─────────────────────────────────────────────────────

    async def save_match(self, match: Match) -> Match:
        self._matches[match.id] = match
        self._match_history.setdefault(match.user_a_id, set()).add(match.user_b_id)
        self._match_history.setdefault(match.user_b_id, set()).add(match.user_a_id)
        return match

    async def get_match(self, match_id: str) -> Optional[Match]:
        return self._matches.get(match_id)

    async def get_user_matches(self, user_id: str) -> list[Match]:
        return [
            m
            for m in self._matches.values()
            if m.user_a_id == user_id or m.user_b_id == user_id
        ]

    async def get_match_history(self) -> dict[str, set[str]]:
        return dict(self._match_history)

    # ── Cycles ──────────────────────────────────────────────────────

    async def save_cycle(self, cycle: MatchCycle) -> MatchCycle:
        self._cycles[cycle.id] = cycle
        return cycle

    async def get_active_cycle(self) -> Optional[MatchCycle]:
        for c in self._cycles.values():
            if c.is_active:
                return c
        return None

    # ── Date Plans ──────────────────────────────────────────────────

    async def save_date_plan(self, plan: DatePlan) -> DatePlan:
        self._date_plans[plan.id] = plan
        return plan

    async def get_date_plan(self, plan_id: str) -> Optional[DatePlan]:
        return self._date_plans.get(plan_id)

    async def get_date_plan_for_match(self, match_id: str) -> Optional[DatePlan]:
        for dp in self._date_plans.values():
            if dp.match_id == match_id:
                return dp
        return None
