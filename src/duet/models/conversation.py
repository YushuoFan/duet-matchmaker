"""Conversation and message models for the AI agent dialogue."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ConversationPhase(str, Enum):
    ONBOARDING_INTRO = "onboarding_intro"
    ONBOARDING_PROFILE = "onboarding_profile"
    ONBOARDING_PREFERENCES = "onboarding_preferences"
    MATCH_PRESENTATION = "match_presentation"
    MATCH_DELIBERATION = "match_deliberation"
    DATE_PLANNING = "date_planning"
    POST_DATE_FEEDBACK = "post_date_feedback"
    IDLE = "idle"


class MessageRole(str, Enum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class Message(BaseModel):
    """A single message in a conversation."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict = Field(default_factory=dict)


class Conversation(BaseModel):
    """An ongoing dialogue between the AI agent and a user."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    phase: ConversationPhase = ConversationPhase.ONBOARDING_INTRO
    messages: list[Message] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Context the agent carries across turns
    extracted_data: dict = Field(default_factory=dict)
    pending_questions: list[str] = Field(default_factory=list)

    # Reference to the match being discussed (if in match/date phases)
    active_match_id: Optional[str] = None

    def add_message(self, role: MessageRole, content: str, **metadata) -> Message:
        msg = Message(role=role, content=content, metadata=metadata)
        self.messages.append(msg)
        self.updated_at = datetime.utcnow()
        return msg

    @property
    def last_agent_message(self) -> Optional[Message]:
        for msg in reversed(self.messages):
            if msg.role == MessageRole.AGENT:
                return msg
        return None

    def to_chat_history(self) -> list[dict[str, str]]:
        """Convert to OpenAI-style message list."""
        role_map = {
            MessageRole.USER: "user",
            MessageRole.AGENT: "assistant",
            MessageRole.SYSTEM: "system",
        }
        return [{"role": role_map[m.role], "content": m.content} for m in self.messages]
