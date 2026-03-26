"""Date planning endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from duet.api.deps import get_repo
from duet.models.date_plan import DatePlan, DateStatus, Venue

router = APIRouter()


class CreateDatePlanRequest(BaseModel):
    match_id: str


class UpdateDatePlanRequest(BaseModel):
    venue_name: Optional[str] = None
    venue_category: Optional[str] = None
    venue_address: Optional[str] = None
    proposed_datetime: Optional[datetime] = None
    activity_description: Optional[str] = None


class ConfirmDateRequest(BaseModel):
    user_id: str


class DatePlanResponse(BaseModel):
    id: str
    match_id: str
    status: str
    venue: Optional[dict] = None
    proposed_datetime: Optional[str] = None
    activity_description: str
    user_a_confirmed: bool
    user_b_confirmed: bool


@router.post("/", response_model=DatePlanResponse, status_code=201)
async def create_date_plan(req: CreateDatePlanRequest):
    repo = get_repo()
    match = await repo.get_match(req.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    existing = await repo.get_date_plan_for_match(req.match_id)
    if existing:
        return _to_response(existing)

    plan = DatePlan(match_id=req.match_id)
    await repo.save_date_plan(plan)
    return _to_response(plan)


@router.patch("/{plan_id}", response_model=DatePlanResponse)
async def update_date_plan(plan_id: str, req: UpdateDatePlanRequest):
    repo = get_repo()
    plan = await repo.get_date_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Date plan not found")

    if req.venue_name:
        plan.venue = Venue(
            name=req.venue_name,
            category=req.venue_category or "other",
            address=req.venue_address,
        )

    if req.proposed_datetime:
        plan.proposed_datetime = req.proposed_datetime

    if req.activity_description:
        plan.activity_description = req.activity_description

    plan.status = DateStatus.PROPOSED
    await repo.save_date_plan(plan)
    return _to_response(plan)


@router.post("/{plan_id}/confirm", response_model=DatePlanResponse)
async def confirm_date(plan_id: str, req: ConfirmDateRequest):
    repo = get_repo()
    plan = await repo.get_date_plan(plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Date plan not found")

    match = await repo.get_match(plan.match_id)
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    if req.user_id == match.user_a_id:
        plan.user_a_confirmed = True
        plan.status = DateStatus.CONFIRMED_A
    elif req.user_id == match.user_b_id:
        plan.user_b_confirmed = True
        plan.status = DateStatus.CONFIRMED_B
    else:
        raise HTTPException(status_code=403, detail="User is not part of this match")

    if plan.user_a_confirmed and plan.user_b_confirmed:
        plan.status = DateStatus.CONFIRMED

    await repo.save_date_plan(plan)
    return _to_response(plan)


@router.get("/match/{match_id}", response_model=DatePlanResponse)
async def get_date_plan_for_match(match_id: str):
    repo = get_repo()
    plan = await repo.get_date_plan_for_match(match_id)
    if not plan:
        raise HTTPException(status_code=404, detail="No date plan for this match")
    return _to_response(plan)


def _to_response(plan: DatePlan) -> DatePlanResponse:
    return DatePlanResponse(
        id=plan.id,
        match_id=plan.match_id,
        status=plan.status.value,
        venue=plan.venue.model_dump() if plan.venue else None,
        proposed_datetime=plan.proposed_datetime.isoformat() if plan.proposed_datetime else None,
        activity_description=plan.activity_description,
        user_a_confirmed=plan.user_a_confirmed,
        user_b_confirmed=plan.user_b_confirmed,
    )
