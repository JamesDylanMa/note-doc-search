from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)

MAX_RETRIES = 3


@dataclass
class DocRecord:
    doc_id: str
    file_name: str
    file_type: str
    doc_type: str = "unknown"
    project: str = ""
    product: str = ""
    attributes: dict = field(default_factory=dict)
    keywords: list = field(default_factory=list)
    classify_method: str = "rule"
    classify_confidence: float = 0.0
    extraction_failed: bool = False


@dataclass
class ChunkRecord:
    chunk_id: str
    doc_id: str
    chunk_idx: int
    page_num: int
    text: str
    keywords: list = field(default_factory=list)
    vector_id: str = ""


class Indexer:
    _embedding_model = None

    def __init__(self, config):
        self.config = config
        self._es = None
        self._milvus_collection = None
        self._neo4j_driver = None

    async def index_document(self, doc, chunks):
        errors = []

        try:
            await self._index_es(doc, chunks)
        except Exception as e:
            logger.error("ES indexing failed for %s: %s", doc.doc_id, e)
            errors.append(["es", str(e)])

        try:
            await self._index_milvus(chunks)
        except Exception as e:
            logger.error("Milvus indexing failed for %s: %s", doc.doc_id, e)
            errors.append(["milvus", str(e)])

        try:
            await self._index_neo4j(doc)
        except Exception as e:
            logger.error("Neo4j indexing failed for %s: %s", doc.doc_id, e)
            errors.append(["neo4j", str(e)])

        return errors

    async def _index_es(self, doc, chunks):
        es = self._get_es()
        es_config = self.config["elasticsearch"]

        body = self.build_es_doc_body(doc)
        for attempt in range(MAX_RETRIES):
            try:
                es.index(index=es_config["doc_index"], id=doc.doc_id, document=body)
                break
            except Exception:
                if attempt == MAX_RETRIES - 1:
                    raise
                await asyncio.sleep(2 ** attempt)

        actions = []
        for chunk in chunks:
            actions.append({"index": {"_index": es_config["chunk_index"], "_id": chunk.chunk_id}})
            actions.append(self.build_es_chunk_body(chunk))

        if actions:
            for attempt in range(MAX_RETRIES):
                try:
                    es.bulk(operations=actions)
                    break
                except Exception:
                    if attempt == MAX_RETRIES - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)

    async def _index_milvus(self, chunks):
        collection = self._get_milvus_collection()
        embeddings = await self._embed_chunks(chunks)

        data = [
            {
                "vector_id": chunk.vector_id or str(uuid.uuid4()),
                "doc_id": chunk.doc_id,
                "chunk_idx": chunk.chunk_idx,
                "embedding": emb,
            }
            for chunk, emb in zip(chunks, embeddings)
        ]

        for attempt in range(MAX_RETRIES):
            try:
                collection.insert(data)
                break
            except Exception:
                if attempt == MAX_RETRIES - 1:
                    raise
                await asyncio.sleep(2 ** attempt)

    async def _index_neo4j(self, doc):
        driver = self._get_neo4j_driver()
        query = """
        MERGE (d:Document {doc_id: $doc_id})
        SET d.doc_type = $doc_type,
            d.project = $project,
            d.product = $product,
            d.file_name = $file_name
        """
        with driver.session() as session:
            for attempt in range(MAX_RETRIES):
                try:
                    session.run(
                        query,
                        doc_id=doc.doc_id,
                        doc_type=doc.doc_type,
                        project=doc.project,
                        product=doc.product,
                        file_name=doc.file_name,
                    )
                    break
                except Exception:
                    if attempt == MAX_RETRIES - 1:
                        raise
                    await asyncio.sleep(2 ** attempt)

    async def _embed_chunks(self, chunks):
        if self.__class__._embedding_model is None:
            from sentence_transformers import SentenceTransformer

            model_name = self.config["embedding"]["model"]
            self.__class__._embedding_model = SentenceTransformer(model_name)

        texts = [c.text for c in chunks]
        batch_size = self.config.get("embedding", {}).get("batch_size", 64)
        embeddings = self._embedding_model.encode(
            texts, batch_size=batch_size, show_progress_bar=False
        )
        return embeddings.tolist()

    def _get_es(self):
        if self._es is None:
            from elasticsearch import Elasticsearch

            cfg = self.config["elasticsearch"]
            self._es = Elasticsearch("http://{}:{}".format(cfg["host"], cfg["port"]))
        return self._es

    def _get_milvus_collection(self):
        if self._milvus_collection is None:
            from pymilvus import Collection, connections

            cfg = self.config["milvus"]
            connections.connect(host=cfg["host"], port=cfg["port"])
            self._milvus_collection = Collection(cfg["collection"])
        return self._milvus_collection

    def _get_neo4j_driver(self):
        if self._neo4j_driver is None:
            from neo4j import GraphDatabase

            cfg = self.config["neo4j"]
            self._neo4j_driver = GraphDatabase.driver(
                cfg["uri"], auth=(cfg["user"], cfg["password"])
            )
        return self._neo4j_driver

    @staticmethod
    def build_es_doc_body(doc):
        return {
            "doc_id": doc.doc_id,
            "file_name": doc.file_name,
            "file_type": doc.file_type,
            "doc_type": doc.doc_type,
            "project": doc.project,
            "product": doc.product,
            "attributes": doc.attributes,
            "keywords": doc.keywords,
            "classify_method": doc.classify_method,
            "classify_confidence": doc.classify_confidence,
            "extraction_failed": doc.extraction_failed,
            "created_at": datetime.now().isoformat(),
        }

    @staticmethod
    def build_es_chunk_body(chunk):
        return {
            "chunk_id": chunk.chunk_id,
            "doc_id": chunk.doc_id,
            "chunk_idx": chunk.chunk_idx,
            "page_num": chunk.page_num,
            "text": chunk.text,
            "keywords": chunk.keywords,
            "vector_id": chunk.vector_id,
        }
