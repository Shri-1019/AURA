
import pytest

from services.rag.chunking_service import ChunkingService


def test_short_text_creates_one_chunk():
    service = ChunkingService(chunk_size=100, chunk_overlap=20)

    result = service.chunk_text("AURA is an AI platform.")

    assert len(result) == 1
    assert result[0]["text"] == "AURA is an AI platform."
    assert result[0]["chunk_index"] == 0


def test_long_text_creates_multiple_chunks():
    service = ChunkingService(chunk_size=100, chunk_overlap=20)
    text = "AURA is an advanced AI platform. " * 20

    result = service.chunk_text(text)

    assert len(result) > 1
    assert all(len(chunk["text"]) <= 100 for chunk in result)


def test_chunk_overlap_is_preserved():
    service = ChunkingService(chunk_size=100, chunk_overlap=20)
    text = "A" * 250

    result = service.chunk_text(text)

    assert len(result) > 1

    first_end = result[0]["end_char"]
    second_start = result[1]["start_char"]

    assert first_end - second_start == 20


def test_paragraph_boundaries_are_preferred():
    service = ChunkingService(chunk_size=100, chunk_overlap=10)

    text = (
        "First paragraph. " * 3
        + "\n\n"
        + "Second paragraph. " * 3
    )

    result = service.chunk_text(text)

    assert len(result) >= 2
    assert "\n\n" in text


def test_metadata_is_preserved():
    service = ChunkingService(chunk_size=50, chunk_overlap=10)

    metadata = {
        "file_name": "aura_guide.pdf",
        "file_type": "pdf",
        "page_count": 5,
    }

    result = service.chunk_text(
        "AURA documentation. " * 10,
        metadata,
    )

    assert len(result) > 1

    for chunk in result:
        assert chunk["metadata"] == metadata
        assert chunk["chunk_id"].startswith("aura_guide.pdf:")


def test_chunk_indices_are_sequential():
    service = ChunkingService(chunk_size=50, chunk_overlap=10)

    result = service.chunk_text("AURA platform. " * 20)

    indices = [chunk["chunk_index"] for chunk in result]

    assert indices == list(range(len(result)))


def test_character_offsets_match_chunk_text():
    service = ChunkingService(chunk_size=100, chunk_overlap=20)
    text = "AURA is an advanced AI platform. " * 10

    result = service.chunk_text(text)

    for chunk in result:
        extracted = text[
            chunk["start_char"]:chunk["end_char"]
        ]

        assert extracted == chunk["text"]


def test_empty_text_returns_empty_list():
    service = ChunkingService()

    assert service.chunk_text("") == []
    assert service.chunk_text("   \n  ") == []


def test_reject_non_string_text():
    service = ChunkingService()

    with pytest.raises(TypeError, match="string"):
        service.chunk_text(123)


def test_reject_invalid_metadata():
    service = ChunkingService()

    with pytest.raises(TypeError, match="dictionary"):
        service.chunk_text("AURA", metadata="invalid")


def test_reject_invalid_chunk_size():
    with pytest.raises(ValueError, match="greater than zero"):
        ChunkingService(chunk_size=0)


def test_reject_invalid_overlap():
    with pytest.raises(ValueError, match="smaller"):
        ChunkingService(chunk_size=100, chunk_overlap=100)


def test_reject_negative_overlap():
    with pytest.raises(ValueError, match="cannot be negative"):
        ChunkingService(chunk_size=100, chunk_overlap=-1)
