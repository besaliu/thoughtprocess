from fastapi import Depends, FastAPI

from app.chunker import chunk_text
from app.coverage import check_coverage
from app.extractor import extract_events
from app.models import TriageRequest, TriageResponse

app = FastAPI(title="Med-Scribe Triage Agent")


def get_llm_client():
    return None


def _build_flags(timeline):
    flags = []
    no_date_count = sum(1 for r in timeline if r.event.date is None)
    if no_date_count:
        flags.append(f"{no_date_count} event(s) had no date")
    no_provider_count = sum(1 for r in timeline if r.event.provider is None)
    if no_provider_count:
        flags.append(f"{no_provider_count} event(s) had no provider")
    low_confidence = [r for r in timeline if r.event.confidence < 0.7]
    if low_confidence:
        flags.append(f"{len(low_confidence)} event(s) flagged for low confidence")
    not_covered = sum(1 for r in timeline if not r.is_covered)
    if not_covered:
        flags.append(f"{not_covered} event(s) not covered by policy")
    return flags


@app.post("/triage", response_model=TriageResponse)
async def triage(request: TriageRequest, llm_client=Depends(get_llm_client)):
    chunks = chunk_text(request.text)

    try:
        events = await extract_events(chunks, llm_client=llm_client)
    except Exception:
        events = []

    timeline = check_coverage(events)
    flags = _build_flags(timeline)
    summary = f"{len(events)} medical event(s) extracted from {len(chunks)} chunk(s)"

    return TriageResponse(timeline=timeline, summary=summary, flags=flags)
