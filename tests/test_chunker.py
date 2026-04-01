from app.chunker import Chunk, chunk_text


class TestShortDocumentSingleChunk:
    def test_short_document_returns_single_chunk(self):
        text = "Patient presents with mild headache."
        result = chunk_text(text, max_token_threshold=2000)
        assert len(result) == 1
        assert result[0].section_label == "Full Document"
        assert result[0].content == text


class TestLongDocumentSplitsAtHeaders:
    def test_splits_at_header_boundaries(self):
        section1 = "Chief Complaint\nPatient has chest pain.\n"
        section2 = "History of Present Illness\nStarted 3 days ago.\n"
        section3 = "Medications\nAspirin 81mg daily.\n"
        text = section1 + section2 + section3
        result = chunk_text(text, max_token_threshold=10)
        assert len(result) == 3
        assert result[0].section_label == "Chief Complaint"
        assert "Patient has chest pain." in result[0].content
        assert result[1].section_label == "History of Present Illness"
        assert "Started 3 days ago." in result[1].content
        assert result[2].section_label == "Medications"
        assert "Aspirin 81mg daily." in result[2].content


class TestCaseInsensitiveHeaders:
    def test_headers_detected_case_insensitively(self):
        text = "CHIEF COMPLAINT\nHeadache.\n" + "medications:\nIbuprofen.\n"
        result = chunk_text(text, max_token_threshold=10)
        assert len(result) == 2
        assert result[0].section_label.lower() == "chief complaint"
        assert "Headache." in result[0].content
        assert result[1].section_label.lower() == "medications"
        assert "Ibuprofen." in result[1].content


class TestNoTextLost:
    def test_concatenated_content_preserves_all_text(self):
        text = (
            "Some preamble text.\n"
            "Chief Complaint\n"
            "Headache and dizziness.\n"
            "Medications\n"
            "Aspirin 81mg daily.\n"
        )
        result = chunk_text(text, max_token_threshold=10)
        # Reconstruct: all chunk content concatenated should contain all
        # non-header text from the original
        all_content = "".join(c.content for c in result)
        # Remove header lines from original for comparison
        import re
        header_pattern = re.compile(
            r"^(Chief Complaint|History of Present Illness|Assessment/Plan|"
            r"Medications|Physical Examination|Review of Systems|"
            r"Past Medical History|Social History|Family History|"
            r"Discharge Instructions):?\s*\n",
            re.IGNORECASE | re.MULTILINE,
        )
        original_without_headers = header_pattern.sub("", text)
        assert all_content == original_without_headers


class TestNoHeadersOverThreshold:
    def test_long_doc_no_headers_returns_single_chunk(self):
        text = "A" * 3000
        result = chunk_text(text, max_token_threshold=2000)
        assert len(result) == 1
        assert result[0].section_label == "Full Document"
        assert result[0].content == text
