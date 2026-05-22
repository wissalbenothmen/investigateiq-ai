"""Phase B + C tests for InvestigateIQ — source corroboration + story-lead PDF."""
from __future__ import annotations

import os
import uuid

import pytest


@pytest.fixture(autouse=True)
def _mock_fraud_gpt():
    os.environ["MOCK_FRAUD_GPT"] = "true"
    yield
    os.environ.pop("MOCK_FRAUD_GPT", None)


async def _make_case(auth_client) -> str:
    res = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": f"Corroboration Case {uuid.uuid4().hex[:6]}",
            "description": "Voice ↔ document corroboration test",
            "classification": "confidential",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


@pytest.mark.asyncio
async def test_entity_extractor_finds_persons_orgs_money():
    from app.services.source_corroboration_analyzer import extract_entities
    txt = (
        "Maria Hernandez confirmed that Cayman Holdings Ltd received "
        "$2.5 million on March 15, 2024 from the Geneva office."
    )
    ents = extract_entities(txt)
    assert "Maria Hernandez" in ents["persons"]
    assert any("Cayman" in o for o in ents["organizations"])
    assert any("$2.5" in m or "2,500,000" in m or "$2.5 million" in m for m in ents["money"])
    assert any("2024" in d for d in ents["dates"])
    assert "Geneva" in ents["places"]


@pytest.mark.asyncio
async def test_corroborate_source_no_transcript(auth_client):
    case_id = await _make_case(auth_client)
    res = await auth_client.post(f"/api/v1/cases/{case_id}/corroborate-source")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "no_transcript"
    assert body["story_leads"] == []


@pytest.mark.asyncio
async def test_corroborate_source_surfaces_leads(auth_client, db_session):
    """Upload a source interview (mock canned transcript), inject a document
    with overlapping entities into the case, then run corroboration."""
    case_id = await _make_case(auth_client)

    # Phase A: upload a source interview (mock transcript mentions Cayman + March + signatures)
    files = {"file": ("interview.wav", b"\x00fake", "audio/wav")}
    up = await auth_client.post(
        f"/api/v1/source-interviews/case/{case_id}/upload", files=files,
    )
    assert up.status_code == 201

    # Inject a document with matching entity text directly into the DB
    # (the documents/upload endpoint is async/Celery-style, this is the
    # deterministic path for tests).
    from app.models.document import InvestigativeDocument
    doc = InvestigativeDocument(
        case_id=uuid.UUID(case_id),
        filename="cayman_wire_records.pdf",
        content_type="application/pdf",
        doc_type="financial_record",
        file_size_bytes=1024,
        page_count=2,
        ocr_text=(
            "Wire transfer schedule. Cayman Holdings Ltd received funds in "
            "late March from senior officials. Signatures verified by notary."
        ),
        sha256_hash="deadbeef" * 8,
        ingestion_status="indexed",
    )
    db_session.add(doc)
    await db_session.commit()

    res = await auth_client.post(f"/api/v1/cases/{case_id}/corroborate-source")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["status"] == "completed"
    assert body["documents_checked"] >= 1
    # Both transcript and document mention "Cayman" → should appear in corroborations
    cayman_corrobs = [
        c for c in body["corroborations"] if "Cayman" in c["entity"]
    ]
    assert cayman_corrobs, body["corroborations"]


@pytest.mark.asyncio
async def test_story_lead_pdf_renders(auth_client, db_session):
    case_id = await _make_case(auth_client)
    files = {"file": ("interview.wav", b"\x00fake", "audio/wav")}
    await auth_client.post(f"/api/v1/source-interviews/case/{case_id}/upload", files=files)

    from app.models.document import InvestigativeDocument
    doc = InvestigativeDocument(
        case_id=uuid.UUID(case_id),
        filename="evidence.pdf",
        content_type="application/pdf",
        doc_type="public_record",
        file_size_bytes=1024,
        page_count=1,
        ocr_text="Cayman Holdings Ltd is referenced in the schedule for late March.",
        sha256_hash="cafebabe" * 8,
        ingestion_status="indexed",
    )
    db_session.add(doc)
    await db_session.commit()

    pdf = await auth_client.get(f"/api/v1/cases/{case_id}/story-lead-report.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content[:4] == b"%PDF"
    assert "investigateiq-story-lead-" in pdf.headers.get("content-disposition", "")
    assert int(pdf.headers.get("x-investigateiq-leads", "0")) >= 0
    assert pdf.headers.get("x-investigateiq-mode") in {"deterministic", "gpt", "fallback", "gpt_attempted", "no_transcript"}


@pytest.mark.asyncio
async def test_story_lead_pdf_unknown_case_404(auth_client):
    res = await auth_client.get(
        "/api/v1/cases/00000000-0000-0000-0000-000000000000/story-lead-report.pdf"
    )
    assert res.status_code == 404
