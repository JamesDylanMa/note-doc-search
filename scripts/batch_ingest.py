"""배치 문서 인제스트. 디렉토리 내 모든 파일을 multiprocessing으로 병렬 처리."""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import uuid
from multiprocessing import Pool, cpu_count
from pathlib import Path

import yaml

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).parent.parent / "config"

# 워커 프로세스별 공유 인스턴스
_classifier = None
_attr_extractor = None


def _init_worker():
    """Pool initializer: 워커 프로세스당 1회만 실행."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    global _classifier, _attr_extractor
    from pipeline.classifier import KeywordClassifier
    from pipeline.attribute_extractor import AttributeExtractor

    _classifier = KeywordClassifier.from_yaml(str(CONFIG_DIR / "keyword_rules.yaml"))
    _attr_extractor = AttributeExtractor.from_yaml(str(CONFIG_DIR / "attribute_rules.yaml"))


def load_config():
    with open(CONFIG_DIR / "settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def process_file(file_path):
    """단일 파일 처리 (워커 프로세스에서 실행)."""
    from pipeline.extractor import extract_text
    from pipeline.chunker import chunk_text

    try:
        extraction = extract_text(file_path)
        if extraction.extraction_failed:
            return {"file": file_path, "status": "extraction_failed"}

        classification = _classifier.classify(extraction.text)
        attributes = _attr_extractor.extract(classification.doc_type, extraction.text)

        doc_id = "DOC_{}".format(uuid.uuid4().hex[:8])
        chunks = chunk_text(extraction.text, doc_id=doc_id)

        return {
            "file": file_path,
            "status": "ok",
            "doc_id": doc_id,
            "doc_type": classification.doc_type,
            "confidence": classification.confidence,
            "chunk_count": len(chunks),
            "keywords": classification.matched_keywords,
            "attributes": attributes,
            "file_type": extraction.file_type,
            "file_name": Path(file_path).name,
            "chunks": [
                {"text": c.text, "chunk_idx": c.chunk_idx, "page_num": c.page_num}
                for c in chunks
            ],
        }
    except Exception as e:
        logger.error("Failed to process %s: %s", file_path, e)
        return {"file": file_path, "status": "error", "error": str(e)}


def index_results(results, config):
    """처리 결과를 ES/Milvus/Neo4j에 벌크 인덱싱."""
    from pipeline.indexer import Indexer, DocRecord, ChunkRecord

    indexer = Indexer(config)
    ok_results = [r for r in results if r["status"] == "ok"]

    async def _index_all():
        total_errors = []
        for r in ok_results:
            doc = DocRecord(
                doc_id=r["doc_id"],
                file_name=r["file_name"],
                file_type=r["file_type"],
                doc_type=r["doc_type"],
                attributes=r.get("attributes", {}),
                keywords=r.get("keywords", []),
                classify_method="rule",
                classify_confidence=r["confidence"],
            )
            chunk_records = [
                ChunkRecord(
                    chunk_id="{}_{}".format(r["doc_id"], c["chunk_idx"]),
                    doc_id=r["doc_id"],
                    chunk_idx=c["chunk_idx"],
                    page_num=c["page_num"],
                    text=c["text"],
                    keywords=r.get("keywords", []),
                )
                for c in r["chunks"]
            ]
            errors = await indexer.index_document(doc, chunk_records)
            if errors:
                total_errors.extend(errors)
                logger.warning("Indexing errors for %s: %s", r["doc_id"], errors)
        return total_errors

    errors = asyncio.run(_index_all())
    logger.info("Indexed %d documents, %d errors", len(ok_results), len(errors))


def main():
    parser = argparse.ArgumentParser(description="Batch document ingest")
    parser.add_argument("input_dir", help="Directory containing documents")
    parser.add_argument("--workers", type=int, default=cpu_count() * 2)
    parser.add_argument("--no-index", action="store_true", help="Skip indexing (dry run)")
    args = parser.parse_args()

    files = [str(f) for f in Path(args.input_dir).rglob("*") if f.is_file()]
    logger.info("Found %d files, using %d workers", len(files), args.workers)

    # 병렬 처리 (워커 초기화 함수로 인스턴스 공유)
    with Pool(args.workers, initializer=_init_worker) as pool:
        results = pool.map(process_file, files)

    ok = sum(1 for r in results if r["status"] == "ok")
    failed = sum(1 for r in results if r["status"] != "ok")
    logger.info("Processed: %d ok, %d failed", ok, failed)

    for r in results:
        if r["status"] == "ok":
            logger.info(
                "  %s -> %s (%s, conf=%.2f, chunks=%d)",
                r["file"], r["doc_id"], r["doc_type"],
                r["confidence"], r["chunk_count"],
            )
        else:
            logger.warning("  %s -> %s", r["file"], r.get("status", "unknown"))

    # 인덱싱
    if not args.no_index:
        config = load_config()
        index_results(results, config)


if __name__ == "__main__":
    main()
