from datetime import date

import pytest
from pydantic import ValidationError

from app.models import CoverageResult, MedicalEvent, TriageRequest, TriageResponse


def test_medical_event_constructs_with_valid_fields():
    event = MedicalEvent(
        event_type="diagnosis",
        description="Type 2 Diabetes Mellitus",
        date=date(2024, 3, 15),
        provider="Dr. Smith",
        source_section="Assessment/Plan",
        confidence=0.95,
    )
    assert event.event_type == "diagnosis"
    assert event.description == "Type 2 Diabetes Mellitus"
    assert event.date == date(2024, 3, 15)
    assert event.provider == "Dr. Smith"
    assert event.source_section == "Assessment/Plan"
    assert event.confidence == 0.95


def test_medical_event_rejects_invalid_event_type():
    with pytest.raises(ValidationError):
        MedicalEvent(
            event_type="surgery",
            description="Appendectomy",
            source_section="Operative Report",
            confidence=0.9,
        )


def test_medical_event_optional_fields_accept_none():
    event = MedicalEvent(
        event_type="treatment",
        description="Physical Therapy",
        source_section="Treatment Plan",
        confidence=0.8,
    )
    assert event.date is None
    assert event.provider is None


def test_medical_event_confidence_as_float():
    event = MedicalEvent(
        event_type="medication",
        description="Metformin 500mg",
        source_section="Medications",
        confidence=0.72,
    )
    assert isinstance(event.confidence, float)
    assert event.confidence == 0.72


def test_coverage_result_constructs_with_coverage():
    event = MedicalEvent(
        event_type="treatment",
        description="Physical Therapy",
        source_section="Treatment Plan",
        confidence=0.9,
    )
    result = CoverageResult(
        event=event,
        is_covered=True,
        matched_policy_item="PT evaluation",
    )
    assert result.is_covered is True
    assert result.matched_policy_item == "PT evaluation"
    assert result.event.description == "Physical Therapy"


def test_coverage_result_accepts_none_for_unmatched():
    event = MedicalEvent(
        event_type="procedure",
        description="Experimental Gene Therapy",
        source_section="Assessment/Plan",
        confidence=0.85,
    )
    result = CoverageResult(event=event, is_covered=False)
    assert result.is_covered is False
    assert result.matched_policy_item is None


def test_triage_response_constructs_with_timeline():
    event = MedicalEvent(
        event_type="diagnosis",
        description="Hypertension",
        source_section="Assessment/Plan",
        confidence=0.95,
    )
    coverage = CoverageResult(event=event, is_covered=True, matched_policy_item="Blood pressure management")
    response = TriageResponse(
        timeline=[coverage],
        summary="1 event extracted",
        flags=["1 event had no date"],
    )
    assert len(response.timeline) == 1
    assert response.summary == "1 event extracted"
    assert "1 event had no date" in response.flags


def test_triage_request_accepts_text():
    request = TriageRequest(text="Patient presents with chest pain...")
    assert request.text == "Patient presents with chest pain..."
