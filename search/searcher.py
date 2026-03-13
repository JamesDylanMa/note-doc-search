from __future__ import annotations

import asyncio
import logging

from search.merger import SearchHit

logger = logging.getLogger(__name__)


def build_es_query(keywords, filters, strategy, size=20):
    bool_query = {}

    filter_clauses = []
    for field_name, value in filters.items():
        filter_clauses.append({"term": {field_name: value}})

    if filter_clauses:
        bool_query["filter"] = filter_clauses

    keyword_text = " ".join(keywords)
    if keyword_text:
        bool_query["must"] = [
            {"match": {"text": {"query": keyword_text, "analyzer": "nori_analyzer"}}}
        ]
    else:
        bool_query["must"] = [{"match_all": {}}]

    return {
        "query": {"bool": bool_query},
        "size": size,
        "highlight": {
            "fields": {"text": {"fragment_size": 200, "number_of_fragments": 3}},
            "pre_tags": ["<em>"],
            "post_tags": ["</em>"],
        },
    }


class HybridSearcher:
    _embedding_model = None

    def __init__(self, config):
        self.config = config
        self._es = None
        self._milvus_collection = None

    async def search_es(self, keywords, filters, strategy, top_k=20):
        es = self._get_es()
        query = build_es_query(keywords, filters, strategy, size=top_k)
        chunk_index = self.config["elasticsearch"]["chunk_index"]

        resp = es.search(index=chunk_index, body=query)

        hits = []
        for h in resp["hits"]["hits"]:
            src = h["_source"]
            highlight = ""
            if "highlight" in h and "text" in h["highlight"]:
                highlight = " ... ".join(h["highlight"]["text"])

            hits.append(
                SearchHit(
                    chunk_id=src.get("chunk_id", h["_id"]),
                    doc_id=src["doc_id"],
                    score=h["_score"],
                    text=src.get("text", ""),
                    page_num=src.get("page_num", 0),
                    highlight=highlight,
                )
            )
        return hits

    async def search_milvus(self, query_text, top_k=20):
        collection = self._get_milvus_collection()
        embedding = self._embed_query(query_text)

        results = collection.search(
            data=[embedding],
            anns_field="embedding",
            param={"metric_type": "COSINE", "params": {"nprobe": 16}},
            limit=top_k,
            output_fields=["doc_id", "chunk_idx"],
        )

        hits = []
        for r in results[0]:
            hits.append(
                SearchHit(
                    chunk_id=str(r.id),
                    doc_id=r.entity.get("doc_id", ""),
                    score=r.distance,
                )
            )
        return hits

    async def search(self, keywords, filters, strategy, raw_query, top_k=20):
        es_task = self.search_es(keywords, filters, strategy, top_k)
        milvus_task = self.search_milvus(raw_query, top_k)

        es_hits, milvus_hits = await asyncio.gather(
            es_task, milvus_task, return_exceptions=True
        )

        if isinstance(es_hits, Exception):
            logger.error("ES search failed: %s", es_hits)
            es_hits = []
        if isinstance(milvus_hits, Exception):
            logger.error("Milvus search failed: %s", milvus_hits)
            milvus_hits = []

        return es_hits, milvus_hits

    def _embed_query(self, text):
        if self.__class__._embedding_model is None:
            from sentence_transformers import SentenceTransformer

            model_name = self.config["embedding"]["model"]
            self.__class__._embedding_model = SentenceTransformer(model_name)
        return self._embedding_model.encode(text).tolist()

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
