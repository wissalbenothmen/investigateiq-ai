"""End-to-end smoke test that touches every router. Runs against in-memory SQLite.

Assertions intentionally loose — this is about reachability, not behaviour. Behavioural
tests live in test_cases.py, test_document_analyzer.py, etc.
"""
from __future__ import annotations
import os
import pytest
import pytest_asyncio
import uuid

os.environ.setdefault("SECRET_KEY", "x" * 48)
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:5023")

from httpx import AsyncClient, ASGITransport  # noqa: E402
from app.main import app  # noqa: E402
from app.database import engine, Base  # noqa: E402


@pytest_asyncio.fixture(scope="module")
async def client():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_meta(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login(client):
    email = f"smoke-{uuid.uuid4().hex[:8]}@iiq.dev"
    r = await client.post("/api/v1/auth/register", json={
        "email": email, "password": "Pa55word!12345", "full_name": "Smoke User",
    })
    assert r.status_code == 201
    body = r.json()
    # Self-registration must NOT grant admin.
    assert body["role"] == "journalist"
    assert body["is_active"] is True

    r = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "Pa55word!12345"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert token

    r = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == email


@pytest.mark.asyncio
async def test_self_elevation_blocked(client):
    """Critical security regression test — used to be a one-curl admin grant."""
    email = f"elev-{uuid.uuid4().hex[:8]}@iiq.dev"
    # Old payload format would inject role="admin" — must still produce a journalist.
    r = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Pa55word!12345", "full_name": "Sneaky", "role": "admin"},
    )
    # Pydantic rejects the extra field (model is strict-ish via field set; if it's accepted, the role
    # must still default to journalist).
    assert r.status_code in (201, 422)
    if r.status_code == 201:
        assert r.json()["role"] == "journalist"


@pytest.mark.asyncio
async def test_full_case_lifecycle(client):
    email = f"flow-{uuid.uuid4().hex[:8]}@iiq.dev"
    await client.post("/api/v1/auth/register", json={
        "email": email, "password": "Pa55word!12345", "full_name": "Flow User",
    })
    token_r = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "Pa55word!12345"},
    )
    auth = {"Authorization": f"Bearer {token_r.json()['access_token']}"}

    # Create a case
    r = await client.post("/api/v1/cases", json={"title": "Smoke Case", "classification": "confidential", "tags": ["smoke"]}, headers=auth)
    assert r.status_code == 201, r.text
    case = r.json()
    assert case["tags"] == ["smoke"]
    case_id = case["id"]

    # List + get + stats
    r = await client.get("/api/v1/cases", headers=auth)
    assert r.status_code == 200
    assert any(c["id"] == case_id for c in r.json())

    r = await client.get(f"/api/v1/cases/{case_id}", headers=auth)
    assert r.status_code == 200

    r = await client.get(f"/api/v1/cases/{case_id}/stats", headers=auth)
    assert r.status_code == 200
    assert r.json()["entities"] == 0

    # Voice records endpoint should return [] for a new case
    r = await client.get(f"/api/v1/cases/{case_id}/voice-records", headers=auth)
    assert r.status_code == 200
    assert r.json() == []
