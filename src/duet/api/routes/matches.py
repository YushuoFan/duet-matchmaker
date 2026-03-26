"""Match endpoints — triggering cycles and viewing matches."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from duet.api.deps import get_engine, get_repo
from duet.models.conversation import ConversationPhase

router = APIRouter()


class MatchResponse(BaseModel):
    id: str
    user_a_id: str
    user_b_id: str
    status: str
    compatibility_score: float
    highlights: list[str]
    pitch_for_a: str
    pitch_for_b: str


class CycleResponse(BaseModel):
    cycle_id: str
    cycle_number: int
    matches_created: int
    matches: list[MatchResponse]


@router.post("/run-cycle", response_model=CycleResponse)
async def run_matching_cycle(cycle_number: int = 1):
    """Trigger a matching cycle for all active users."""
    repo = get_repo()
    engine = get_engine()

    active_users = await repo.list_active_users()
    if len(active_users) < 2:
        raise HTTPException(
            status_code=400,
            detail=f"Need at least 2 active users, got {len(active_users)}",
        )

    user_prefs = []
    for u in active_users:
        prefs = await repo.get_preferences(u.id)
        if prefs:
            user_prefs.append((u, prefs))

    cycle = engine.create_cycle(cycle_number=cycle_number)
    await repo.save_cycle(cycle)

    history = await repo.get_match_history()
    matches = engine.run_cycle(cycle, user_prefs, history)

    responses = []
    for m in matches:
        await repo.save_match(m)

        # Set up conversations for match presentation
        for uid in (m.user_a_id, m.user_b_id):
            conv = await repo.get_active_conversation(uid)
            if conv:
                conv.phase = ConversationPhase.MATCH_PRESENTATION
                conv.active_match_id = m.id
                await repo.save_conversation(conv)

        responses.append(_to_response(m))

    return CycleResponse(
        cycle_id=cycle.id,
        cycle_number=cycle.cycle_number,
        matches_created=len(matches),
        matches=responses,
    )


@router.get("/user/{user_id}", response_model=list[MatchResponse])
async def get_user_matches(user_id: str):
    repo = get_repo()
    matches = await repo.get_user_matches(user_id)
    return [_to_response(m) for m in matches]


@router.get("/{match_id}", response_model=MatchResponse)
async def get_match(match_id: str):
    repo = get_repo()
    match = await repo.get_match(match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    return _to_response(match)


def _to_response(match) -> MatchResponse:
    return MatchResponse(
        id=match.id,
        user_a_id=match.user_a_id,
        user_b_id=match.user_b_id,
        status=match.status.value,
        compatibility_score=match.compatibility.overall_score,
        highlights=match.compatibility.highlights,
        pitch_for_a=match.pitch_for_a,
        pitch_for_b=match.pitch_for_b,
    )
