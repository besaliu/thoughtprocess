import datetime
from unittest.mock import AsyncMock

import pytest

from app.chunker import Chunk
from app.extractor import extract_events
from app.models import MedicalEvent


def _make_mock_client(responses_by_chunk: dict[str, list[MedicalEvent]]):
    """Create a mock LLM client that returns predetermined events per chunk content."""
    client = AsyncMock()

    async def _fake_extract(chunk: Chunk) -> list[MedicalEvent]:
        return responses_by_chunk.get(chunk.content, [])

    client.extract = _fake_extract
    return client


# 1. Single chunk extraction returns MedicalEvent list (mocked LLM)
@pytest.mark.asyncio
async def test_single_chunk_extraction():
    chunk = Chunk(section_label="Assessment/Plan", content="Patient has diabetes.")
    expected = [
        MedicalEvent(
            event_type="diagnosis",
            description="Diabetes",
            date=datetime.date(2025, 1, 15),
            provider="Dr. Smith",
            source_section="Assessment/Plan",
            confidence=0.95,
        )
    ]
    mock_client = _make_mock_client({"Patient has diabetes.": expected})
    result = await extract_events([chunk], llm_client=mock_client)
    assert len(result) == 1
    assert result[0].event_type == "diagnosis"
    assert result[0].description == "Diabetes"
    assert result[0].source_section == "Assessment/Plan"


# 2. Multiple chunks extracted in parallel return combined events (mocked LLM)
@pytest.mark.asyncio
async def test_multiple_chunks_parallel():
    chunk1 = Chunk(section_label="Assessment/Plan", content="Patient has diabetes.")
    chunk2 = Chunk(section_label="Medications", content="Started metformin 500mg.")

    events1 = [
        MedicalEvent(
            event_type="diagnosis",
            description="Diabetes",
            date=datetime.date(2025, 1, 15),
            source_section="Assessment/Plan",
            confidence=0.95,
        )
    ]
    events2 = [
        MedicalEvent(
            event_type="medication",
            description="Metformin 500mg",
            date=datetime.date(2025, 1, 15),
            source_section="Medications",
            confidence=0.90,
        )
    ]
    mock_client = _make_mock_client({
        "Patient has diabetes.": events1,
        "Started metformin 500mg.": events2,
    })
    result = await extract_events([chunk1, chunk2], llm_client=mock_client)
    assert len(result) == 2
    descriptions = {e.description for e in result}
    assert descriptions == {"Diabetes", "Metformin 500mg"}


# 3. Dedup merges duplicate events, keeping higher confidence
@pytest.mark.asyncio
async def test_dedup_keeps_higher_confidence():
    chunk1 = Chunk(section_label="Assessment/Plan", content="chunk1")
    chunk2 = Chunk(section_label="History of Present Illness", content="chunk2")

    dup_low = MedicalEvent(
        event_type="diagnosis",
        description="Diabetes",
        date=datetime.date(2025, 1, 15),
        provider="Dr. A",
        source_section="Assessment/Plan",
        confidence=0.80,
    )
    dup_high = MedicalEvent(
        event_type="diagnosis",
        description="Diabetes",
        date=datetime.date(2025, 1, 15),
        provider="Dr. B",
        source_section="History of Present Illness",
        confidence=0.95,
    )
    mock_client = _make_mock_client({
        "chunk1": [dup_low],
        "chunk2": [dup_high],
    })
    result = await extract_events([chunk1, chunk2], llm_client=mock_client)
    assert len(result) == 1
    assert result[0].confidence == 0.95
    assert result[0].provider == "Dr. B"


# 4. Dedup preserves non-duplicate events
@pytest.mark.asyncio
async def test_dedup_preserves_non_duplicates():
    chunk1 = Chunk(section_label="Assessment/Plan", content="chunk1")
    chunk2 = Chunk(section_label="Medications", content="chunk2")

    event1 = MedicalEvent(
        event_type="diagnosis",
        description="Diabetes",
        date=datetime.date(2025, 1, 15),
        source_section="Assessment/Plan",
        confidence=0.90,
    )
    event2 = MedicalEvent(
        event_type="medication",
        description="Metformin 500mg",
        date=datetime.date(2025, 1, 15),
        source_section="Medications",
        confidence=0.85,
    )
    mock_client = _make_mock_client({
        "chunk1": [event1],
        "chunk2": [event2],
    })
    result = await extract_events([chunk1, chunk2], llm_client=mock_client)
    assert len(result) == 2
    descriptions = {e.description for e in result}
    assert descriptions == {"Diabetes", "Metformin 500mg"}


# 5. Empty chunk list returns empty events
@pytest.mark.asyncio
async def test_empty_chunks_returns_empty():
    mock_client = AsyncMock()
    result = await extract_events([], llm_client=mock_client)
    assert result == []
