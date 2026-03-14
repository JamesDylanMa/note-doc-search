from __future__ import annotations

import os
import time
import uuid
import shutil
import logging
import tempfile
from datetime import datetime
from pathlib import Path

import yaml
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from api.chat import router as chat_router
from api.workspace import router as workspace_router
from api.dashboard import router as dashboard_router
from api.graph_api import router as graph_router
from api.session import SessionStore
from llm.router import LLMRouter

from search.query_analyzer import QueryAnalyzer
from search.searcher import HybridSearcher
from search.merger import rrf_merge
from search.graph_expander import GraphExpander
from pipeline.extractor import extract_text
from pipeline.chunker import chunk_text
from pipeline.classifier import KeywordClassifier
from pipeline.attribute_extractor import AttributeExtractor
from pipeline.indexer import Indexer, DocRecord, ChunkRecord
from llm.fallback import LLMFallback

logger = logging.getLogger(__name__)

app = FastAPI(title="Doc Search API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Config
CONFIG_DIR = Path(__file__).parent.parent / "config"
CONFIG_PATH = CONFIG_DIR / "settings.yaml"
config = {}
if CONFIG_PATH.exists():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

# Load config and init services
try:
    with open("config/settings.yaml", "r", encoding="utf-8") as f:
        _config = yaml.safe_load(f)
except FileNotFoundError:
    _config = {}

app.state.session = SessionStore()
app.state.llm_router = LLMRouter(
    strategy=_config.get("llm_router", {}).get("strategy", "ollama_first"),
    config=_config,
)

# Include routers
app.include_router(chat_router)
app.include_router(workspace_router)
app.include_router(dashboard_router)
app.include_router(graph_router)

# Serve Vue frontend build (mounted last so API routes take priority)
_dist_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")


def mount_frontend():
    """Mount static files after all routes are registered."""
    if os.path.isdir(_dist_path):
        from fastapi.staticfiles import StaticFiles
        app.mount("/assets", StaticFiles(directory=os.path.join(_dist_path, "assets")), name="assets")

        @app.get("/")
        async def serve_index():
            from fastapi.responses import FileResponse
            return FileResponse(os.path.join(_dist_path, "index.html"))


mount_frontend()

# Lazy-init globals
analyzer = None
searcher = None
expander = None
classifier = None
attr_extractor = None
indexer = None
llm_fallback = None

PENDING_KEYWORDS_PATH = CONFIG_DIR / "pending_keywords.yaml"


def _init_search():
    global analyzer, searcher, expander
    if analyzer is None:
        kw_path = CONFIG_DIR / "keyword_rules.yaml"
        known_types = []
        if kw_path.exists():
            with open(kw_path, "r", encoding="utf-8") as f:
                rules = yaml.safe_load(f)
                known_types = list(rules.keys())
        analyzer = QueryAnalyzer(known_types=known_types)
        searcher = HybridSearcher(config)
        expander = GraphExpander(config)


def _init_pipeline():
    global classifier, attr_extractor, indexer, llm_fallback
    if classifier is None:
        kw_path = CONFIG_DIR / "keyword_rules.yaml"
        attr_path = CONFIG_DIR / "attribute_rules.yaml"
        classifier = KeywordClassifier.from_yaml(str(kw_path))
        attr_extractor = AttributeExtractor.from_yaml(str(attr_path))
        indexer = Indexer(config)

        llm_cfg = config.get("llm", {})
        with open(kw_path, "r", encoding="utf-8") as f:
            kw_rules = yaml.safe_load(f)
        llm_fallback = LLMFallback(
            model=llm_cfg.get("model", "claude-sonnet-4-20250514"),
            daily_limit=llm_cfg.get("daily_limit", 10000),
            known_types=list(kw_rules.keys()),
        )


def _log_pending_keywords(llm_result):
    """LLM 분류 결과를 pending_keywords.yaml에 기록."""
    entry = {
        "doc_type": llm_result.doc_type,
        "keywords": llm_result.keywords,
        "confidence": llm_result.confidence,
        "timestamp": datetime.now().isoformat(),
    }
    existing = []
    if PENDING_KEYWORDS_PATH.exists():
        with open(PENDING_KEYWORDS_PATH, "r", encoding="utf-8") as f:
            existing = yaml.safe_load(f) or []
    existing.append(entry)
    with open(PENDING_KEYWORDS_PATH, "w", encoding="utf-8") as f:
        yaml.dump(existing, f, allow_unicode=True)


# --- Models ---

class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=20, ge=1, le=100)


class SearchResponse(BaseModel):
    query: str
    total_hits: int
    took_ms: int
    results: list
    related_documents: list


class IngestResponse(BaseModel):
    doc_id: str
    doc_type: str
    classify_method: str
    classify_confidence: float
    chunk_count: int
    errors: list


# --- Endpoints ---

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/status")
def status():
    _init_pipeline()
    return {
        "status": "ok",
        "llm_daily_count": llm_fallback.daily_count if llm_fallback else 0,
        "llm_daily_limit": llm_fallback.daily_limit if llm_fallback else 0,
    }


@app.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest):
    return await execute_search(req)


@app.post("/ingest", response_model=IngestResponse)
async def ingest(file: UploadFile = File(...)):
    _init_pipeline()

    safe_filename = Path(file.filename).name if file.filename else "upload"
    with tempfile.NamedTemporaryFile(
        delete=False, suffix="_{}".format(safe_filename)
    ) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        # 1. 텍스트 추출
        extraction = extract_text(tmp_path)

        # 빈 텍스트 경고
        if not extraction.extraction_failed and not extraction.text.strip():
            logger.warning("Empty text extracted from: %s", safe_filename)

        # 2. 분류 (룰 → LLM 폴백)
        classification = classifier.classify(extraction.text)
        classify_method = "rule"

        if classification.doc_type == "unknown" and not llm_fallback.is_over_limit():
            llm_result = await llm_fallback.classify(extraction.text)
            if llm_result.doc_type != "unknown":
                classification.doc_type = llm_result.doc_type
                classification.confidence = llm_result.confidence
                classification.matched_keywords = llm_result.keywords
                classify_method = "llm"
                _log_pending_keywords(llm_result)

        # 3. 속성 추출 (정규식 → LLM 폴백)
        attributes = attr_extractor.extract(classification.doc_type, extraction.text)
        if not attributes and classification.doc_type != "unknown":
            attr_path = CONFIG_DIR / "attribute_rules.yaml"
            with open(attr_path, "r", encoding="utf-8") as f:
                attr_rules = yaml.safe_load(f)
            fields = list(attr_rules.get(classification.doc_type, {}).keys())
            if fields and not llm_fallback.is_over_limit():
                attributes = await llm_fallback.extract_attributes(
                    extraction.text, classification.doc_type, fields
                )

        # 4. 청킹
        doc_id = "DOC_{}".format(uuid.uuid4().hex[:8])
        chunks = chunk_text(extraction.text, doc_id=doc_id)

        # 5. 인덱싱
        doc_record = DocRecord(
            doc_id=doc_id,
            file_name=safe_filename,
            file_type=extraction.file_type,
            doc_type=classification.doc_type,
            attributes=attributes,
            keywords=classification.matched_keywords,
            classify_method=classify_method,
            classify_confidence=classification.confidence,
            extraction_failed=extraction.extraction_failed,
        )
        chunk_records = [
            ChunkRecord(
                chunk_id="{}_{}".format(doc_id, c.chunk_idx),
                doc_id=doc_id,
                chunk_idx=c.chunk_idx,
                page_num=c.page_num,
                text=c.text,
                keywords=classification.matched_keywords,
            )
            for c in chunks
        ]
        errors = await indexer.index_document(doc_record, chunk_records)

        return IngestResponse(
            doc_id=doc_id,
            doc_type=classification.doc_type,
            classify_method=classify_method,
            classify_confidence=round(classification.confidence, 4),
            chunk_count=len(chunks),
            errors=errors,
        )
    finally:
        os.unlink(tmp_path)


async def execute_search(req):
    _init_search()
    start = time.time()

    # 1. 쿼리 분석
    plan = analyzer.analyze(req.query)

    # 2. ES + Milvus 병렬 검색
    es_hits, milvus_hits = await searcher.search(
        keywords=plan.keywords,
        filters=plan.filters,
        strategy=plan.strategy,
        raw_query=req.query,
        top_k=req.top_k,
    )

    # 3. RRF 병합
    search_cfg = config.get("search", {})
    merged = rrf_merge(
        es_hits,
        milvus_hits,
        k=search_cfg.get("rrf_k", 60),
        es_weight=search_cfg.get("es_weight", 1.0),
        milvus_weight=search_cfg.get("milvus_weight", 1.0),
    )

    # 4. Neo4j 그래프 확장
    top_doc_ids = list({h.doc_id for h in merged[:10]})
    related = await expander.expand(
        doc_ids=top_doc_ids,
        min_score=0.7,
        limit=search_cfg.get("graph_expand_limit", 10),
    )

    took_ms = int((time.time() - start) * 1000)

    # 5. 결과 구성
    results = []
    for hit in merged[: req.top_k]:
        results.append(
            {
                "doc_id": hit.doc_id,
                "chunk_id": hit.chunk_id,
                "score": round(hit.score, 4),
                "text": hit.text,
                "page_num": hit.page_num,
                "highlight": hit.highlight,
            }
        )

    related_docs = [
        {
            "doc_id": r.doc_id,
            "file_name": r.file_name,
            "doc_type": r.doc_type,
            "similarity": round(r.similarity, 4),
            "via": r.via,
        }
        for r in related
    ]

    return {
        "query": req.query,
        "total_hits": len(merged),
        "took_ms": took_ms,
        "results": results,
        "related_documents": related_docs,
    }
