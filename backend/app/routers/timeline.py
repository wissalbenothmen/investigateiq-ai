from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict
from datetime import date, datetime
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.timeline_event import TimelineEvent

router = APIRouter(prefix="/timeline", tags=["timeline"])


class TimelineEventCreate(BaseModel):
    case_id: uuid.UUID
    event_date: date
    description: str
    significance: str = "medium"
    entity_ids: list[str] | None = None
    document_ids: list[str] | None = None


class TimelineEventResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    event_date: date
    description: str
    significance: str
    entity_ids: str
    document_ids: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


@router.post("", response_model=TimelineEventResponse, status_code=201)
async def create_event(
    event_data: TimelineEventCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TimelineEventResponse:
    """Add a timeline event."""
    event = TimelineEvent(
        case_id=event_data.case_id,
        event_date=event_data.event_date,
        description=event_data.description,
        significance=event_data.significance,
    )
    if event_data.entity_ids:
        event.set_entity_ids(event_data.entity_ids)
    if event_data.document_ids:
        event.set_document_ids(event_data.document_ids)

    db.add(event)
    await db.commit()
    await db.refresh(event)
    return TimelineEventResponse.model_validate(event)


@router.get("/{event_id}", response_model=TimelineEventResponse)
async def get_event(
    event_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TimelineEventResponse:
    """Get timeline event details."""
    result = await db.execute(select(TimelineEvent).where(TimelineEvent.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return TimelineEventResponse.model_validate(event)


@router.get("/case/{case_id}", response_model=list[TimelineEventResponse])
async def get_case_timeline(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    significance: str | None = None,
) -> list[TimelineEventResponse]:
    """Get timeline for a case, chronologically ordered."""
    stmt = select(TimelineEvent).where(TimelineEvent.case_id == case_id)

    if significance:
        stmt = stmt.where(TimelineEvent.significance == significance)

    stmt = stmt.order_by(TimelineEvent.event_date)
    result = await db.execute(stmt)
    events = result.scalars().all()
    return [TimelineEventResponse.model_validate(e) for e in events]


@router.post("/case/{case_id}/detect-gaps")
async def detect_timeline_gaps(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Detect gaps in timeline."""
    result = await db.execute(
        select(TimelineEvent)
        .where(TimelineEvent.case_id == case_id)
        .order_by(TimelineEvent.event_date)
    )
    events = result.scalars().all()

    if len(events) < 2:
        return {"gaps": [], "total_span_days": 0}

    gaps = []
    for i in range(len(events) - 1):
        current = events[i]
        next_event = events[i + 1]
        gap_days = (next_event.event_date - current.event_date).days

        if gap_days > 30:
            gaps.append(
                {
                    "preceding_event": current.description,
                    "following_event": next_event.description,
                    "gap_days": gap_days,
                }
            )

    total_span = (events[-1].event_date - events[0].event_date).days
    return {"gaps": gaps, "total_span_days": total_span, "event_count": len(events)}


@router.post("/case/{case_id}/detect-inconsistencies")
async def detect_inconsistencies(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Detect temporal inconsistencies in timeline."""
    result = await db.execute(
        select(TimelineEvent)
        .where(TimelineEvent.case_id == case_id)
        .order_by(TimelineEvent.event_date)
    )
    events = result.scalars().all()

    inconsistencies = []

    for i, event in enumerate(events):
        if event.significance == "critical":
            for j in range(i + 1, min(i + 10, len(events))):
                next_event = events[j]
                gap_days = (next_event.event_date - event.event_date).days

                if gap_days > 365 and event.significance == "critical":
                    inconsistencies.append(
                        {
                            "event": event.description,
                            "issue": "Critical event followed by long gap",
                            "gap_days": gap_days,
                            "severity": "medium",
                        }
                    )

    return {"inconsistencies": inconsistencies, "event_count": len(events)}


@router.delete("/{event_id}")
async def delete_event(
    event_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a timeline event."""
    result = await db.execute(select(TimelineEvent).where(TimelineEvent.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    await db.delete(event)
    await db.commit()
    return {"status": "deleted", "event_id": str(event_id)}
