"""Source-interview voice router — Phase A from the audit-pipeline recipe.

POST /api/v1/source-interviews/case/{case_id}/upload  — audio → diarized → SourceInterview
GET  /api/v1/source-interviews/case/{case_id}         — list with diarized transcripts
"""
from __future__ import annotations

import os
import tempfile
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.investigation_case import InvestigationCase
from app.models.source_interview import SourceInterview
from app.services.whisper_service import WhisperService

router = APIRouter(prefix="/source-interviews", tags=["source-interviews"])

_ALLOWED_AUDIO_EXT = {".wav", ".mp3", ".m4a", ".mp4", ".webm", ".ogg", ".flac"}


def _validate_audio_filename(filename: str) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="Missing filename")
    ext = os.path.splitext(filename)[1].lower()
    if ext not in _ALLOWED_AUDIO_EXT:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported audio type {ext!r}. Allowed: {sorted(_ALLOWED_AUDIO_EXT)}",
        )
    return ext


def _serialize(s: SourceInterview) -> Dict[str, Any]:
    return {
        "id": str(s.id),
        "case_id": str(s.case_id),
        "source_id": str(s.source_id) if s.source_id else None,
        "voice_file_url": s.voice_file_url,
        "voice_transcript": s.voice_transcript,
        "transcript_status": s.transcript_status,
        "diarized_segments": s.diarized_segments or [],
        "speaker_count": s.speaker_count,
        "protection_level": s.protection_level,
        "is_redacted": s.is_redacted == "true",
        "provider": s.provider,
        "model": s.model,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


@router.post("/case/{case_id}/upload", status_code=status.HTTP_201_CREATED)
async def upload_source_interview(
    case_id: uuid.UUID,
    file: UploadFile = File(...),
    source_id: Optional[uuid.UUID] = Form(None),
    protection_level: str = Form("anonymous"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a recorded source interview → Whisper diarized transcript → SourceInterview row."""
    case_q = await db.execute(
        select(InvestigationCase).where(InvestigationCase.id == case_id)
    )
    if not case_q.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation case not found")

    ext = _validate_audio_filename(file.filename or "")
    content_bytes = await file.read()
    if not content_bytes:
        raise HTTPException(status_code=400, detail="Empty audio file")

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(content_bytes)
        tmp_path = tmp.name

    try:
        whisper = WhisperService()
        result = await whisper.transcribe_with_diarization(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    if "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])

    transcript = result.get("transcript", "") or ""
    segments = result.get("segments", []) or []

    interview = SourceInterview(
        case_id=case_id,
        source_id=source_id,
        interviewer_id=current_user.id,
        voice_file_url=f"blob://source-interviews/{file.filename}",
        voice_transcript=transcript,
        transcript_status="completed" if transcript else "failed",
        diarized_segments=segments,
        speaker_count=int(result.get("speaker_count", 0)),
        protection_level=protection_level,
        provider=result.get("provider"),
        model=result.get("model"),
    )
    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    return _serialize(interview)


@router.get("/case/{case_id}")
async def list_source_interviews(
    case_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    case_q = await db.execute(
        select(InvestigationCase).where(InvestigationCase.id == case_id)
    )
    if not case_q.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Investigation case not found")

    q = await db.execute(
        select(SourceInterview)
        .where(SourceInterview.case_id == case_id)
        .order_by(SourceInterview.created_at.desc())
    )
    return [_serialize(s) for s in q.scalars().all()]
