from __future__ import annotations
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict, Field

from app.auth import get_current_user, require_role
from app.database import get_db
from app.models.connection import EntityConnection
from app.models.document import InvestigativeDocument
from app.models.entity import Entity
from app.models.investigation_case import InvestigationCase
from app.models.source_interview import SourceInterview
from app.models.timeline_event import TimelineEvent
from app.models.user import User
from app.services.audit_service import AuditService
from app.services.source_corroboration_analyzer import SourceCorroborationAnalyzer
from app.services.story_lead_report_service import render_story_lead_pdf, safe_pdf_filename

router = APIRouter(prefix="/cases", tags=["cases"])


# ---------- Schemas ----------


class CaseCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=512)
    description: str | None = None
    classification: str = "confidential"
    tags: list[str] | None = None


class CaseUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    status: str | None = None
    classification: str | None = None
    tags: list[str] | None = None


class CaseResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    status: str
    classification: str
    lead_investigator_id: uuid.UUID | None
    tags: list[str]
    storage_quota_bytes: int
    storage_used_bytes: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_case(cls, c: InvestigationCase) -> "CaseResponse":
        data = {col.name: getattr(c, col.name) for col in c.__table__.columns}
        data["tags"] = c.get_tags()
        return cls.model_validate(data)


class CaseStats(BaseModel):
    case_id: uuid.UUID
    entities: int
    documents: int
    connections: int
    timeline_events: int
    sources: int
    storage_used_bytes: int


# ---------- CRUD ----------


def _user_can_access(case: InvestigationCase, user: User) -> bool:
    """Today: lead + admin + analyst + investigator + editor see all cases.
    Plain `journalist` only sees cases they lead. Refines later when tenancy lands."""
    if user.role in ("admin", "analyst", "investigator", "editor"):
        return True
    return case.lead_investigator_id == user.id or case.created_by_id == user.id


@router.post("", response_model=CaseResponse, status_code=201)
async def create_case(
    case_data: CaseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    """Create a new investigation case."""
    case = InvestigationCase(
        title=case_data.title,
        description=case_data.description,
        classification=case_data.classification,
        lead_investigator_id=current_user.id,
        created_by_id=current_user.id,
    )
    if case_data.tags:
        case.set_tags(case_data.tags)
    db.add(case)
    await db.commit()
    await db.refresh(case)
    await AuditService.log_data_modification(
        db=db, actor_id=current_user.id, target_type="case",
        target_id=case.id, change_summary=f"created '{case.title}'",
    )
    await db.commit()
    return CaseResponse.from_orm_case(case)


@router.get("", response_model=list[CaseResponse])
async def list_cases(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
    status: str | None = None,
    q: str | None = None,
) -> list[CaseResponse]:
    """List cases accessible to the current user. Filterable by `status` and `q`."""
    limit = min(max(limit, 1), 200)
    stmt = select(InvestigationCase).order_by(InvestigationCase.created_at.desc())

    if current_user.role == "journalist":
        stmt = stmt.where(
            (InvestigationCase.lead_investigator_id == current_user.id)
            | (InvestigationCase.created_by_id == current_user.id)
        )
    if status:
        stmt = stmt.where(InvestigationCase.status == status)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(InvestigationCase.title.ilike(like))

    result = await db.execute(stmt.offset(skip).limit(limit))
    cases = result.scalars().all()
    return [CaseResponse.from_orm_case(c) for c in cases]


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    """Get case details."""
    result = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if not _user_can_access(case, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")
    return CaseResponse.from_orm_case(case)


@router.get("/{case_id}/stats", response_model=CaseStats)
async def get_case_stats(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseStats:
    """Roll-up counts for the case detail page."""
    case_res = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = case_res.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if not _user_can_access(case, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    e = await db.execute(select(func.count()).select_from(Entity).where(Entity.case_id == case_id))
    d = await db.execute(select(func.count()).select_from(InvestigativeDocument).where(InvestigativeDocument.case_id == case_id))
    c = await db.execute(select(func.count()).select_from(EntityConnection).where(EntityConnection.case_id == case_id))
    t = await db.execute(select(func.count()).select_from(TimelineEvent).where(TimelineEvent.case_id == case_id))
    s = await db.execute(select(func.count()).select_from(SourceInterview).where(SourceInterview.case_id == case_id))

    return CaseStats(
        case_id=case_id,
        entities=int(e.scalar() or 0),
        documents=int(d.scalar() or 0),
        connections=int(c.scalar() or 0),
        timeline_events=int(t.scalar() or 0),
        sources=int(s.scalar() or 0),
        storage_used_bytes=int(case.storage_used_bytes or 0),
    )


@router.patch("/{case_id}", response_model=CaseResponse)
async def update_case(
    case_id: uuid.UUID,
    case_data: CaseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    """Update case details."""
    result = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if not _user_can_access(case, current_user):
        raise HTTPException(status_code=403, detail="Forbidden")

    changes: dict[str, Any] = {}
    for field in ("title", "description", "status", "classification"):
        value = getattr(case_data, field)
        if value is not None:
            changes[field] = {"from": getattr(case, field), "to": value}
            setattr(case, field, value)
    if case_data.tags is not None:
        changes["tags"] = {"from": case.get_tags(), "to": case_data.tags}
        case.set_tags(case_data.tags)
    case.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.commit()
    await db.refresh(case)
    if changes:
        await AuditService.log_data_modification(
            db=db, actor_id=current_user.id, target_type="case", target_id=case.id,
            change_summary=", ".join(changes.keys()),
            old_values={k: v["from"] for k, v in changes.items()},
            new_values={k: v["to"] for k, v in changes.items()},
        )
        await db.commit()
    return CaseResponse.from_orm_case(case)


@router.post("/{case_id}/assign/{investigator_id}", response_model=CaseResponse,
             dependencies=[Depends(require_role("investigator", "editor", "admin"))])
async def assign_investigator(
    case_id: uuid.UUID,
    investigator_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    """Assign lead investigator to case."""
    result = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.lead_investigator_id = investigator_id
    await db.commit()
    await db.refresh(case)
    return CaseResponse.from_orm_case(case)


@router.delete("/{case_id}",
               dependencies=[Depends(require_role("editor", "admin"))])
async def archive_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Archive (soft delete) a case."""
    result = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    case.status = "archived"
    case.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.commit()
    return {"status": "archived", "case_id": str(case_id)}


# ---------- Source corroboration + Story-lead PDF ----------


async def _gather_corroboration(case_id: uuid.UUID, db: AsyncSession):
    case_q = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = case_q.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Investigation case not found")

    si = await db.execute(
        select(SourceInterview).where(SourceInterview.case_id == case_id)
        .order_by(SourceInterview.created_at.desc())
    )
    latest = si.scalars().first()
    transcript = (latest.voice_transcript if latest else "") or ""

    doc_q = await db.execute(
        select(InvestigativeDocument).where(InvestigativeDocument.case_id == case_id)
    )
    docs = doc_q.scalars().all()
    doc_tuples = [(d.id, d.filename, d.ocr_text or "") for d in docs]

    analyzer = SourceCorroborationAnalyzer()
    result = await analyzer.analyze(transcript, doc_tuples)
    return case, transcript, docs, result


@router.post("/{case_id}/corroborate-source")
async def corroborate_source(
    case_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cross-validate the latest source-interview transcript against every document in the case."""
    case, transcript, docs, result = await _gather_corroboration(case_id, db)
    return {
        "status": "completed" if transcript else "no_transcript",
        "mode": result.get("mode"),
        "case_id": str(case_id),
        "transcript_excerpt": transcript[:500],
        "documents_checked": len(docs),
        "entities": result.get("entities", {}),
        "corroborations": result.get("corroborations", []),
        "uncorroborated": result.get("uncorroborated", []),
        "story_leads": result.get("story_leads", []),
    }


@router.get("/{case_id}/story-lead-report.pdf")
async def generate_story_lead_pdf(
    case_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Render the story-lead PDF."""
    case, transcript, docs, result = await _gather_corroboration(case_id, db)
    pdf_bytes = render_story_lead_pdf(
        case={"title": case.title, "classification": case.classification, "status": case.status},
        transcript=transcript or None,
        documents=[{"document_id": str(d.id), "filename": d.filename} for d in docs],
        entities=result.get("entities", {}),
        corroborations=result.get("corroborations", []),
        uncorroborated=result.get("uncorroborated", []),
        story_leads=result.get("story_leads", []),
        generated_by=getattr(current_user, "email", None) or str(current_user.id),
    )
    await AuditService.log_export(
        db=db, actor_id=current_user.id, project_id=case_id,
        export_type="story_lead_pdf", document_count=len(docs),
    )
    await db.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe_pdf_filename(case.title)}"',
            "X-InvestigateIQ-Leads": str(len(result.get("story_leads", []))),
            "X-InvestigateIQ-Mode": result.get("mode", "unknown"),
        },
    )


# ---------- Voice records (previously in _phase_bc_endpoints.py) ----------


def _serialize_voice(s: SourceInterview) -> dict[str, Any]:
    return {
        "id": str(s.id),
        "case_id": str(s.case_id),
        "voice_transcript": s.voice_transcript or "",
        "transcript_status": s.transcript_status,
        "provider": s.provider,
        "model": s.model,
        "diarized_segments": s.diarized_segments or [],
        "speaker_count": s.speaker_count,
        "protection_level": s.protection_level,
        "is_redacted": (s.is_redacted == "true") if isinstance(s.is_redacted, str) else bool(s.is_redacted),
        "voice_file_url": s.voice_file_url,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


@router.get("/{case_id}/voice-records")
async def list_case_voice_records(
    case_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """List source-interview voice records (transcripts + diarized segments) for a case."""
    case_q = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    if not case_q.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation case not found")

    q = await db.execute(
        select(SourceInterview).where(SourceInterview.case_id == case_id)
        .order_by(SourceInterview.created_at.desc())
    )
    return [_serialize_voice(s) for s in q.scalars().all()]
