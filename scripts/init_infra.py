"""인프라 초기화: ES 매핑(nori), Milvus 컬렉션(IVF_SQ8), Neo4j 인덱스 생성."""
from __future__ import annotations

import yaml
from pathlib import Path


def load_config():
    cfg_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    with open(cfg_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def init_es(config):
    from elasticsearch import Elasticsearch

    cfg = config["elasticsearch"]
    es = Elasticsearch("http://{}:{}".format(cfg["host"], cfg["port"]))

    if not es.indices.exists(index=cfg["doc_index"]):
        es.indices.create(
            index=cfg["doc_index"],
            body={
                "mappings": {
                    "properties": {
                        "doc_id": {"type": "keyword"},
                        "file_name": {"type": "keyword"},
                        "file_type": {"type": "keyword"},
                        "doc_type": {"type": "keyword"},
                        "project": {"type": "keyword"},
                        "product": {"type": "keyword"},
                        "keywords": {"type": "keyword"},
                        "classify_method": {"type": "keyword"},
                        "classify_confidence": {"type": "float"},
                        "extraction_failed": {"type": "boolean"},
                        "created_at": {"type": "date"},
                    }
                }
            },
        )
        print("[OK] Created ES index: {}".format(cfg["doc_index"]))

    if not es.indices.exists(index=cfg["chunk_index"]):
        es.indices.create(
            index=cfg["chunk_index"],
            body={
                "settings": {
                    "analysis": {
                        "analyzer": {
                            "nori_analyzer": {
                                "type": "custom",
                                "tokenizer": "nori_tokenizer",
                                "filter": ["lowercase"],
                            }
                        }
                    }
                },
                "mappings": {
                    "properties": {
                        "chunk_id": {"type": "keyword"},
                        "doc_id": {"type": "keyword"},
                        "chunk_idx": {"type": "integer"},
                        "page_num": {"type": "integer"},
                        "text": {"type": "text", "analyzer": "nori_analyzer"},
                        "keywords": {"type": "keyword"},
                        "vector_id": {"type": "keyword"},
                    }
                },
            },
        )
        print("[OK] Created ES index: {}".format(cfg["chunk_index"]))


def init_milvus(config):
    from pymilvus import (
        connections,
        Collection,
        CollectionSchema,
        FieldSchema,
        DataType,
        utility,
    )

    cfg = config["milvus"]
    emb_cfg = config["embedding"]
    connections.connect(host=cfg["host"], port=cfg["port"])

    if not utility.has_collection(cfg["collection"]):
        schema = CollectionSchema(
            fields=[
                FieldSchema("vector_id", DataType.VARCHAR, max_length=64, is_primary=True),
                FieldSchema("doc_id", DataType.VARCHAR, max_length=64),
                FieldSchema("chunk_idx", DataType.INT64),
                FieldSchema(
                    "embedding", DataType.FLOAT_VECTOR, dim=emb_cfg["dimension"]
                ),
            ]
        )
        col = Collection(cfg["collection"], schema)
        col.create_index(
            "embedding",
            {
                "index_type": "IVF_SQ8",
                "metric_type": "COSINE",
                "params": {"nlist": 1024},
            },
        )
        print("[OK] Created Milvus collection: {}".format(cfg["collection"]))


def init_neo4j(config):
    from neo4j import GraphDatabase

    cfg = config["neo4j"]
    driver = GraphDatabase.driver(cfg["uri"], auth=(cfg["user"], cfg["password"]))
    with driver.session() as session:
        session.run(
            "CREATE INDEX doc_id_idx IF NOT EXISTS FOR (d:Document) ON (d.doc_id)"
        )
        session.run(
            "CREATE INDEX doc_type_idx IF NOT EXISTS FOR (d:Document) ON (d.doc_type)"
        )
    driver.close()
    print("[OK] Created Neo4j indexes")


if __name__ == "__main__":
    config = load_config()
    init_es(config)
    init_milvus(config)
    init_neo4j(config)
    print("\n[ALL DONE] Infrastructure initialized")
