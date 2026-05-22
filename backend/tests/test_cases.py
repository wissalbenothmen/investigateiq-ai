from __future__ import annotations
import pytest


@pytest.mark.asyncio
async def test_create_case(auth_client):
    """Test creating an investigation case."""
    response = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Corruption Investigation",
            "description": "Investigation into alleged corporate misconduct",
            "classification": "confidential",
            "tags": ["corruption", "financial_crimes"],
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Corruption Investigation"
    assert data["status"] == "active"
    assert data["classification"] == "confidential"


@pytest.mark.asyncio
async def test_get_case(auth_client):
    """Test retrieving case details."""
    create_response = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Test Case",
            "description": "Test",
            "classification": "internal",
        },
    )
    case_id = create_response.json()["id"]

    response = await auth_client.get(f"/api/v1/cases/{case_id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == case_id
    assert data["title"] == "Test Case"


@pytest.mark.asyncio
async def test_list_cases(auth_client):
    """Test listing cases."""
    await auth_client.post(
        "/api/v1/cases",
        json={"title": "Case 1", "classification": "confidential"},
    )
    await auth_client.post(
        "/api/v1/cases",
        json={"title": "Case 2", "classification": "restricted"},
    )

    response = await auth_client.get("/api/v1/cases")

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2


@pytest.mark.asyncio
async def test_update_case(auth_client):
    """Test updating case details."""
    create_response = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Original Title",
            "description": "Original",
            "classification": "confidential",
        },
    )
    case_id = create_response.json()["id"]

    response = await auth_client.patch(
        f"/api/v1/cases/{case_id}",
        json={
            "title": "Updated Title",
            "status": "on_hold",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["status"] == "on_hold"


@pytest.mark.asyncio
async def test_archive_case(auth_client, editor_token):
    """Archive now requires editor+ role. Journalist creates → editor archives."""
    create_response = await auth_client.post(
        "/api/v1/cases",
        json={"title": "Case to Archive", "classification": "internal"},
    )
    case_id = create_response.json()["id"]

    response = await auth_client.delete(
        f"/api/v1/cases/{case_id}",
        headers={"Authorization": f"Bearer {editor_token}"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


@pytest.mark.asyncio
async def test_case_not_found(auth_client):
    """Test accessing non-existent case."""
    import uuid

    fake_id = uuid.uuid4()
    response = await auth_client.get(f"/api/v1/cases/{fake_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_case_with_tags(auth_client):
    """Test creating case with multiple tags."""
    response = await auth_client.post(
        "/api/v1/cases",
        json={
            "title": "Tagged Case",
            "tags": ["tag1", "tag2", "tag3"],
            "classification": "restricted",
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert "tag1" in data["tags"]
