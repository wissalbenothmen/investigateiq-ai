"""Phase E — Voice Transcript Viewer endpoint tests for project_23_investigateiq_ai."""
from __future__ import annotations

import pytest


async def _make_case(auth_client) -> str:
    res = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Voice Transcript Viewer Case",
            "description": "Phase E viewer test",
            "classification": "confidential",
            "tags": ["voice_viewer"],
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


@pytest.mark.asyncio
async def test_voice_records_viewer_empty(auth_client):
    case_id = await _make_case(auth_client)
    res = await auth_client.get(f"/api/v1/cases/{case_id}/voice-records")
    assert res.status_code == 200, res.text
    assert res.json() == []


@pytest.mark.asyncio
async def test_voice_records_viewer_lists_diarized_segments(auth_client):
    """After source-interview upload, /cases/{id}/voice-records returns transcript + segments."""
    case_id = await _make_case(auth_client)
    files = {"file": ("interview.wav", b"\x00fake_audio_bytes", "audio/wav")}
    data = {"protection_level": "anonymous"}
    up = await auth_client.post(
        f"/api/v1/source-interviews/case/{case_id}/upload",
        files=files,
        data=data,
    )
    assert up.status_code == 201, up.text

    res = await auth_client.get(f"/api/v1/cases/{case_id}/voice-records")
    assert res.status_code == 200, res.text
    items = res.json()
    assert isinstance(items, list)
    assert len(items) == 1
    record = items[0]
    assert record["voice_transcript"], "transcript must be populated"
    assert record["transcript_status"] == "completed"
    assert isinstance(record["diarized_segments"], list)
    assert len(record["diarized_segments"]) >= 2
    # Diarized segments must include speaker labels
    speakers = {seg.get("speaker") for seg in record["diarized_segments"]}
    assert speakers and all(isinstance(s, str) for s in speakers)
    assert record["speaker_count"] >= 2
    assert record["protection_level"] == "anonymous"


@pytest.mark.asyncio
async def test_voice_records_viewer_unknown_case_404(auth_client):
    res = await auth_client.get(
        "/api/v1/cases/00000000-0000-0000-0000-000000000000/voice-records"
    )
    assert res.status_code == 404
