"""Dependency injection for the API layer."""

from __future__ import annotations

from typing import Optional

from duet.agent.matchmaker import MatchmakerAgent
from duet.db.repository import InMemoryRepository
from duet.engine.matcher import MatchingEngine
from duet.engine.scoring import CompatibilityScorer

_repo: Optional[InMemoryRepository] = None
_agent: Optional[MatchmakerAgent] = None
_engine: Optional[MatchingEngine] = None


class StubLLMClient:
    """Stub LLM that returns canned responses. Swap for real OpenAI client in production."""

    async def chat(self, messages: list[dict[str, str]]) -> str:
        system = messages[0]["content"] if messages else ""

        if "welcome" in system.lower() or "first conversation" in system.lower():
            return (
                "Hey there! Welcome to Duet. I'm your personal matchmaker, "
                "and I'm excited to get to know you. Instead of endless swiping, "
                "I'll hand-pick one great match for you each week.\n\n"
                "Let's start with the fun part — tell me a bit about yourself. "
                "What do you do, and what does a perfect weekend look like for you?"
            )
        if "looking for in a partner" in system.lower() or "preferences" in system.lower():
            return (
                "That's really helpful to know! Now I have a great picture of who you are. "
                "Let me ask — what are you looking for in a partner? "
                "Think about the qualities that matter most to you."
            )
        if "match" in system.lower() and "present" in system.lower():
            return (
                "I've found someone I think you'll really click with! "
                "Let me tell you a bit about them..."
            )
        if "date" in system.lower() and "plan" in system.lower():
            return (
                "Great, let's set up your date! "
                "What days work best for you this week?"
            )
        return (
            "That's great to hear! Tell me more — "
            "I want to make sure I find you the perfect match."
        )

    async def extract_json(self, prompt: str) -> dict:
        return {}


def init_dependencies() -> None:
    global _repo, _agent, _engine
    _repo = InMemoryRepository()
    llm = StubLLMClient()
    _agent = MatchmakerAgent(llm=llm)
    _engine = MatchingEngine(scorer=CompatibilityScorer())


def get_repo() -> InMemoryRepository:
    if _repo is None:
        init_dependencies()
    return _repo  # type: ignore[return-value]


def get_agent() -> MatchmakerAgent:
    if _agent is None:
        init_dependencies()
    return _agent  # type: ignore[return-value]


def get_engine() -> MatchingEngine:
    if _engine is None:
        init_dependencies()
    return _engine  # type: ignore[return-value]
