import pytest
from pipeline.indexer import Indexer, DocRecord, ChunkRecord


def test_doc_record_creation():
    doc = DocRecord(
        doc_id="DOC001",
        file_name="test.pdf",
        file_type="pdf",
        doc_type="계약서",
        keywords=["계약", "갑", "을"],
        classify_method="rule",
        classify_confidence=0.85,
    )
    assert doc.doc_id == "DOC001"
    assert doc.doc_type == "계약서"


def test_chunk_record_creation():
    chunk = ChunkRecord(
        chunk_id="DOC001_0",
        doc_id="DOC001",
        chunk_idx=0,
        page_num=1,
        text="텍스트 내용",
        keywords=["계약"],
    )
    assert chunk.chunk_id == "DOC001_0"


def test_build_es_doc_body():
    doc = DocRecord(
        doc_id="DOC001",
        file_name="test.pdf",
        file_type="pdf",
        doc_type="계약서",
        keywords=["계약"],
        classify_method="rule",
        classify_confidence=0.9,
    )
    body = Indexer.build_es_doc_body(doc)
    assert body["doc_id"] == "DOC001"
    assert body["doc_type"] == "계약서"
    assert "keywords" in body
    assert "extraction_failed" in body


def test_build_es_chunk_body():
    chunk = ChunkRecord(
        chunk_id="DOC001_0",
        doc_id="DOC001",
        chunk_idx=0,
        page_num=1,
        text="텍스트",
        keywords=["계약"],
    )
    body = Indexer.build_es_chunk_body(chunk)
    assert body["doc_id"] == "DOC001"
    assert body["text"] == "텍스트"
