"""Phase A — source-interview transcription tests for InvestigateIQ."""
from __future__ import annotations

import pytest


async def _make_case(auth_client) -> str:
    res = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Voice Source Interview Case",
            "description": "Testing source-interview voice surface",
            "classification": "confidential",
            "tags": ["voice_test"],
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


@pytest.mark.asyncio
async def test_source_interview_lifecycle(auth_client):
    """Upload source-interview audio → mock Whisper → diarized transcript persisted."""
    case_id = await _make_case(auth_client)

    files = {"file": ("interview.wav", b"\x00fake_audio_bytes", "audio/wav")}
    data = {"protection_level": "anonymous"}
    up = await auth_client.post(
        f"/api/v1/source-interviews/case/{case_id}/upload",
        files=files,
        data=data,
    )
    assert up.status_code == 201, up.text
    body = up.json()
    assert body["case_id"] == case_id
    assert body["transcript_status"] == "completed"
    assert body["voice_transcript"], "transcript should be populated"
    assert body["protection_level"] == "anonymous"
    # Diarization splits into segments with alternating speakers
    assert isinstance(body["diarized_segments"], list)
    assert len(body["diarized_segments"]) >= 2
    speakers = {seg["speaker"] for seg in body["diarized_segments"]}
    assert speakers == {"source", "journalist"}
    # Mock canned interview transcript mentions Cayman / signatures
    assert ("Cayman" in body["voice_transcript"]
            or "signatures" in body["voice_transcript"])

    listed = await auth_client.get(f"/api/v1/source-interviews/case/{case_id}")
    assert listed.status_code == 200
    items = listed.json()
    assert len(items) == 1
    assert items[0]["id"] == body["id"]


@pytest.mark.asyncio
async def test_source_interview_rejects_bad_extension(auth_client):
    case_id = await _make_case(auth_client)
    res = await auth_client.post(
        f"/api/v1/source-interviews/case/{case_id}/upload",
        files={"file": ("note.txt", b"hi", "text/plain")},
    )
    assert res.status_code == 415


@pytest.mark.asyncio
async def test_source_interview_unknown_case_404(auth_client):
    res = await auth_client.get(
        "/api/v1/source-interviews/case/00000000-0000-0000-0000-000000000000"
    )
    assert res.status_code == 404
