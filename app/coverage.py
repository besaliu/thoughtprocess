from typing import List

from app.models import CoverageResult, MedicalEvent

POLICY_COVERAGE = {
    "physical_therapy": ["PT evaluation", "therapeutic exercise", "physical therapy"],
    "imaging": ["X-ray", "MRI", "CT scan"],
    "medications": ["Metformin", "Lisinopril", "Atorvastatin"],
    "surgery": ["appendectomy", "knee replacement"],
    "mental_health": [
        "cognitive behavioral therapy",
        "psychiatric evaluation",
    ],
}


def check_coverage(
    events: List[MedicalEvent],
    policy: dict = POLICY_COVERAGE,
) -> List[CoverageResult]:
    results: List[CoverageResult] = []

    for event in events:
        desc_lower = event.description.lower()
        matched_item = None

        for items in policy.values():
            for item in items:
                item_lower = item.lower()
                if item_lower in desc_lower or desc_lower in item_lower:
                    matched_item = item
                    break
            if matched_item:
                break

        results.append(
            CoverageResult(
                event=event,
                is_covered=matched_item is not None,
                matched_policy_item=matched_item,
            )
        )

    return results
