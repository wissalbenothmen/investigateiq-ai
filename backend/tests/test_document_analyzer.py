from __future__ import annotations
import pytest
from app.services.document_analyzer import DocumentAnalyzer


@pytest.mark.asyncio
async def test_extract_entities():
    """Test entity extraction from document text."""
    text = """
    John Smith, CEO of Acme Corporation, met with Jane Doe from Federal Reserve on 2024-01-15.
    The company received $5 million in funding. They are located in New York, USA.
    Reference: Smith v. Acme Corp, 2023-456789
    """

    entities = await DocumentAnalyzer.extract_entities(text, "correspondence")

    assert isinstance(entities, dict)
    assert "persons" in entities
    assert "organizations" in entities
    assert "dates" in entities
    assert "locations" in entities
    assert "amounts" in entities


@pytest.mark.asyncio
async def test_classify_document():
    """Test document classification."""
    text = "DECLARATION OF JUDGMENT: The court finds in favor of plaintiff..."
    classification = await DocumentAnalyzer.classify_document(text, "judgment.pdf")

    assert isinstance(classification, str)
    assert classification in [
        "court_filing",
        "financial_record",
        "correspondence",
        "leaked_doc",
        "public_record",
        "interview_transcript",
    ]


@pytest.mark.asyncio
async def test_assess_relevance():
    """Test document relevance assessment."""
    text = "John Smith purchased Acme Corporation in 2023 for $50 million."
    keywords = ["Acme Corporation", "ownership", "financial transaction"]

    relevance = await DocumentAnalyzer.assess_relevance(text, keywords)

    assert isinstance(relevance, float)
    assert 0.0 <= relevance <= 1.0


@pytest.mark.asyncio
async def test_extract_entities_empty():
    """Test entity extraction with empty text."""
    entities = await DocumentAnalyzer.extract_entities("", "unknown")

    assert isinstance(entities, dict)
    assert "persons" in entities


@pytest.mark.asyncio
async def test_classify_unsupported_type():
    """Test classification returns default for empty text."""
    classification = await DocumentAnalyzer.classify_document("", "unknown.txt")

    assert classification == "public_record"
