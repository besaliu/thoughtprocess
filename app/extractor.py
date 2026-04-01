import asyncio
from typing import List

from app.chunker import Chunk
from app.models import MedicalEvent


def _dedup_events(events: List[MedicalEvent]) -> List[MedicalEvent]:
    """Deduplicate events by (event_type, description, date), keeping highest confidence."""
    best: dict[tuple, MedicalEvent] = {}
    for event in events:
        key = (event.event_type, event.description, event.date)
        if key not in best or event.confidence > best[key].confidence:
            best[key] = event
    return list(best.values())


async def _extract_from_chunk(chunk: Chunk, llm_client) -> List[MedicalEvent]:
    """Extract medical events from a single chunk using the LLM client."""
    events = await llm_client.extract(chunk)
    # Ensure source_section is populated from the chunk
    for event in events:
        event.source_section = chunk.section_label
    return events


async def extract_events(
    chunks: List[Chunk], llm_client=None
) -> List[MedicalEvent]:
    """Extract medical events from chunks, process in parallel, and deduplicate."""
    if not chunks:
        return []

    tasks = [_extract_from_chunk(chunk, llm_client) for chunk in chunks]
    results = await asyncio.gather(*tasks)

    all_events: List[MedicalEvent] = []
    for event_list in results:
        all_events.extend(event_list)

    return _dedup_events(all_events)
