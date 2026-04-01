import re
from dataclasses import dataclass
from typing import List

HEADERS = [
    "Chief Complaint",
    "History of Present Illness",
    "Assessment/Plan",
    "Medications",
    "Physical Examination",
    "Review of Systems",
    "Past Medical History",
    "Social History",
    "Family History",
    "Discharge Instructions",
]

_HEADER_PATTERN = re.compile(
    r"^(" + "|".join(re.escape(h) for h in HEADERS) + r"):?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


@dataclass
class Chunk:
    section_label: str
    content: str


def chunk_text(text: str, max_token_threshold: int = 2000) -> List[Chunk]:
    if len(text) <= max_token_threshold:
        return [Chunk(section_label="Full Document", content=text)]

    matches = list(_HEADER_PATTERN.finditer(text))

    if not matches:
        return [Chunk(section_label="Full Document", content=text)]

    chunks: List[Chunk] = []

    # Text before the first header
    if matches[0].start() > 0:
        pre_text = text[: matches[0].start()]
        if pre_text.strip():
            chunks.append(Chunk(section_label="Full Document", content=pre_text))

    for i, match in enumerate(matches):
        label = match.group(1)
        content_start = match.end()
        if i + 1 < len(matches):
            content_end = matches[i + 1].start()
        else:
            content_end = len(text)
        content = text[content_start:content_end]
        # Strip the leading newline that follows the header line
        if content.startswith("\n"):
            content = content[1:]
        chunks.append(Chunk(section_label=label, content=content))

    return chunks
