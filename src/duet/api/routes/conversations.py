"""Conversation endpoints — the core chat interface."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from duet.api.deps import get_agent, get_repo
from duet.models.conversation import Conversation

router = APIRouter()


class SendMessageRequest(BaseModel):
    user_id: str
    message: str


class MessageResponse(BaseModel):
    conversation_id: str
    phase: str
    agent_reply: str
    user_updates: dict
    profile_extractions: dict
    preference_extractions: dict
    match_updates: dict


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    phase: str
    message_count: int
    messages: list[dict]


@router.post("/send", response_model=MessageResponse)
async def send_message(req: SendMessageRequest):
    repo = get_repo()
    agent = get_agent()

    user = await repo.get_user(req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    conversation = await repo.get_active_conversation(req.user_id)
    if not conversation:
        conversation = Conversation(user_id=req.user_id)
        await repo.save_conversation(conversation)

    match = None
    match_user = None
    date_plan = None
    if conversation.active_match_id:
        match = await repo.get_match(conversation.active_match_id)
        if match:
            other_id = (
                match.user_b_id if match.user_a_id == req.user_id else match.user_a_id
            )
            match_user = await repo.get_user(other_id)
            date_plan = await repo.get_date_plan_for_match(match.id)

    prefs = await repo.get_preferences(req.user_id)

    result = await agent.respond(
        conversation=conversation,
        user=user,
        user_message=req.message,
        match=match,
        match_user=match_user,
        preferences=prefs,
        date_plan=date_plan,
    )

    if result.profile_extractions:
        _apply_profile_extractions(user, result.profile_extractions)
    if result.preference_extractions and prefs:
        _apply_preference_extractions(prefs, result.preference_extractions)
        await repo.save_preferences(prefs)
    if result.user_updates:
        for key, val in result.user_updates.items():
            setattr(user, key, val)
    if result.match_updates and match:
        for key, val in result.match_updates.items():
            setattr(match, key, val)
        await repo.save_match(match)

    await repo.save_user(user)
    await repo.save_conversation(conversation)

    return MessageResponse(
        conversation_id=conversation.id,
        phase=result.phase.value,
        agent_reply=result.reply,
        user_updates=result.user_updates,
        profile_extractions=result.profile_extractions,
        preference_extractions=result.preference_extractions,
        match_updates=result.match_updates,
    )


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(conversation_id: str):
    repo = get_repo()
    conv = await repo.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationResponse(
        id=conv.id,
        user_id=conv.user_id,
        phase=conv.phase.value,
        message_count=len(conv.messages),
        messages=[
            {
                "role": m.role.value,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in conv.messages
        ],
    )


@router.get("/user/{user_id}", response_model=ConversationResponse)
async def get_user_conversation(user_id: str):
    repo = get_repo()
    conv = await repo.get_active_conversation(user_id)
    if not conv:
        raise HTTPException(status_code=404, detail="No active conversation")
    return ConversationResponse(
        id=conv.id,
        user_id=conv.user_id,
        phase=conv.phase.value,
        message_count=len(conv.messages),
        messages=[
            {
                "role": m.role.value,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in conv.messages
        ],
    )


def _apply_profile_extractions(user, extractions: dict) -> None:
    profile = user.profile
    for key in ("occupation", "education", "location_city", "communication_style",
                "relationship_goals"):
        if key in extractions and extractions[key]:
            setattr(profile, key, extractions[key])
    for key in ("interests", "values", "personality_traits"):
        if key in extractions and extractions[key]:
            existing = set(getattr(profile, key))
            existing.update(extractions[key])
            setattr(profile, key, list(existing))
    if "lifestyle" in extractions and extractions["lifestyle"]:
        profile.lifestyle.update(extractions["lifestyle"])


def _apply_preference_extractions(prefs, extractions: dict) -> None:
    if "deal_breakers" in extractions:
        from duet.models.preferences import DealBreaker
        for db in extractions["deal_breakers"]:
            prefs.deal_breakers.append(
                DealBreaker(category=db.get("category", ""), value=db.get("value", ""))
            )
    for key in ("desired_interests", "desired_values", "desired_personality"):
        if key in extractions and extractions[key]:
            existing = set(getattr(prefs, key))
            existing.update(extractions[key])
            setattr(prefs, key, list(existing))
    if "ideal_partner_description" in extractions:
        prefs.ideal_partner_description = extractions["ideal_partner_description"]
