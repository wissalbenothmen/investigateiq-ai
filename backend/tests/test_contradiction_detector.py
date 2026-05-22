from __future__ import annotations
import pytest
from app.services.contradiction_detector import ContradictionDetector


@pytest.mark.asyncio
async def test_detect_contradictions():
    """Test detection of contradictions between claims."""
    claims = [
        {
            "text": "John Smith was CEO of Acme from 2020 to 2023",
            "document_id": "doc1",
            "document_type": "financial_record",
        },
        {
            "text": "John Smith became CEO of Acme in 2021",
            "document_id": "doc2",
            "document_type": "news_article",
        },
    ]

    contradictions = await ContradictionDetector.detect_contradictions(claims)

    assert isinstance(contradictions, list)


@pytest.mark.asyncio
async def test_analyze_claim_pair():
    """Test detailed contradiction analysis between two claims."""
    claim_a = "The transaction occurred on January 15, 2023"
    claim_b = "The transaction occurred on February 20, 2023"

    result = await ContradictionDetector.analyze_claim_pair(claim_a, claim_b)

    assert isinstance(result, dict)
    assert "is_contradiction" in result
    assert "confidence" in result
    assert "explanation" in result


@pytest.mark.asyncio
async def test_classify_contradiction_severity():
    """Test contradiction severity classification."""
    contradiction = "CEO name differs: John Smith vs James Smith"
    entities = ["Acme Corporation", "CEO"]

    severity = await ContradictionDetector.classify_contradiction_severity(
        contradiction, entities, case_sensitivity="high"
    )

    assert severity in ["critical", "high", "medium", "low"]


@pytest.mark.asyncio
async def test_generate_contradiction_report():
    """Test contradiction report generation."""
    contradictions = [
        {
            "claim_a": "Claim A text",
            "claim_b": "Claim B text",
            "contradiction_type": "factual",
            "severity": "high",
        }
    ]

    report = await ContradictionDetector.generate_contradiction_report(contradictions)

    assert isinstance(report, dict)
    assert "total_contradictions" in report
    assert "by_severity" in report
    assert "recommendations" in report


@pytest.mark.asyncio
async def test_empty_claims():
    """Test with empty claims list."""
    contradictions = await ContradictionDetector.detect_contradictions([])

    assert contradictions == []


@pytest.mark.asyncio
async def test_single_claim():
    """Test with single claim (no contradictions possible)."""
    claims = [
        {
            "text": "Single claim",
            "document_id": "doc1",
        }
    ]

    contradictions = await ContradictionDetector.detect_contradictions(claims)

    assert contradictions == []
