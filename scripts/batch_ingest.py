"""배치 문서 인제스트. 디렉토리 내 모든 파일을 multiprocessing으로 병렬 처리."""
from __future__ import annotations

import argparse
import logging
import uuid
from multiprocessing import Pool, cpu_count
from pathlib import Path

import yaml

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CONFIG_DIR = Path(__file__).parent.parent / "config"


def load_config():
    with open(CONFIG_DIR / "settings.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def process_file(file_path):
    """단일 파일 처리 (워커 프로세스에서 실행)."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from pipeline.extractor import extract_text
    from pipeline.chunker import chunk_text
    from pipeline.classifier import KeywordClassifier
    from pipeline.attribute_extractor import AttributeExtractor

    classifier = KeywordClassifier.from_yaml(str(CONFIG_DIR / "keyword_rules.yaml"))
    attr_extractor = AttributeExtractor.from_yaml(str(CONFIG_DIR / "attribute_rules.yaml"))

    try:
        extraction = extract_text(file_path)
        if extraction.extraction_failed:
            return {"file": file_path, "status": "extraction_failed"}

        classification = classifier.classify(extraction.text)
        attributes = attr_extractor.extract(classification.doc_type, extraction.text)

        doc_id = "DOC_{}".format(uuid.uuid4().hex[:8])
        chunks = chunk_text(extraction.text, doc_id=doc_id)

        return {
            "file": file_path,
            "status": "ok",
            "doc_id": doc_id,
            "doc_type": classification.doc_type,
            "confidence": classification.confidence,
            "chunk_count": len(chunks),
        }
    except Exception as e:
        logger.error("Failed to process %s: %s", file_path, e)
        return {"file": file_path, "status": "error", "error": str(e)}


def main():
    parser = argparse.ArgumentParser(description="Batch document ingest")
    parser.add_argument("input_dir", help="Directory containing documents")
    parser.add_argument("--workers", type=int, default=cpu_count() * 2)
    args = parser.parse_args()

    files = [str(f) for f in Path(args.input_dir).rglob("*") if f.is_file()]
    logger.info("Found %d files, using %d workers", len(files), args.workers)

    with Pool(args.workers) as pool:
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
            logger.warning("  %s -> %s", r["file"], r["status"])


if __name__ == "__main__":
    main()
