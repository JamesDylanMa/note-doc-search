import pytest
from pipeline.chunker import chunk_text, Chunk


def test_short_text_single_chunk():
    chunks = chunk_text("짧은 텍스트입니다.", doc_id="DOC001")
    assert len(chunks) == 1
    assert chunks[0].doc_id == "DOC001"
    assert chunks[0].chunk_idx == 0
    assert chunks[0].text == "짧은 텍스트입니다."


def test_long_text_multiple_chunks():
    text = "테스트 문장입니다. " * 200
    chunks = chunk_text(text, doc_id="DOC002", chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert chunks[1].text[:20] in chunks[0].text


def test_empty_text():
    chunks = chunk_text("", doc_id="DOC003")
    assert len(chunks) == 0


def test_chunk_metadata():
    chunks = chunk_text("테스트 문장", doc_id="DOC004", page_num=3)
    assert chunks[0].page_num == 3
    assert chunks[0].doc_id == "DOC004"


def test_overlap_exceeding_chunk_size_no_infinite_loop():
    """overlap >= chunk_size일 때 무한루프 방어 확인."""
    text = "테스트 문장입니다. " * 50
    chunks = chunk_text(text, doc_id="DOC005", chunk_size=100, overlap=200)
    assert len(chunks) > 0  # 크래시/무한루프 없이 결과 반환
