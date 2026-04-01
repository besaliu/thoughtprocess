import pytest
from app.models import MedicalEvent, CoverageResult
from app.coverage import check_coverage, POLICY_COVERAGE


def _make_event(description: str, event_type: str = "treatment") -> MedicalEvent:
    return MedicalEvent(
        event_type=event_type,
        description=description,
        source_section="test",
        confidence=0.9,
    )


class TestExactMatch:
    """1. Exact match: event description matches a policy item exactly (case-insensitive)."""

    def test_exact_match_same_case(self):
        events = [_make_event("PT evaluation")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "PT evaluation"

    def test_exact_match_different_case(self):
        events = [_make_event("pt evaluation")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "PT evaluation"

    def test_exact_match_upper_case(self):
        events = [_make_event("METFORMIN", event_type="medication")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "Metformin"


class TestSubstringMatch:
    """2. Substring/fuzzy match: event description contains a policy item as substring."""

    def test_description_contains_policy_item(self):
        events = [_make_event("Underwent MRI of the lumbar spine", event_type="procedure")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "MRI"

    def test_policy_item_contains_description(self):
        events = [_make_event("X-ray", event_type="procedure")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "X-ray"


class TestNoMatch:
    """3. No match: event description doesn't match anything."""

    def test_no_match(self):
        events = [_make_event("acupuncture session")]
        results = check_coverage(events)
        assert len(results) == 1
        assert results[0].is_covered is False
        assert results[0].matched_policy_item is None


class TestMultipleEvents:
    """4. Multiple events with mixed coverage results."""

    def test_mixed_coverage(self):
        events = [
            _make_event("PT evaluation"),
            _make_event("acupuncture session"),
            _make_event("knee replacement", event_type="procedure"),
        ]
        results = check_coverage(events)
        assert len(results) == 3

        assert results[0].is_covered is True
        assert results[0].matched_policy_item == "PT evaluation"

        assert results[1].is_covered is False
        assert results[1].matched_policy_item is None

        assert results[2].is_covered is True
        assert results[2].matched_policy_item == "knee replacement"


class TestEmptyList:
    """5. Empty event list returns empty results."""

    def test_empty_events(self):
        results = check_coverage([])
        assert results == []
