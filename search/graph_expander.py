from __future__ import annotations

import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RelatedDoc:
    doc_id: str
    file_name: str = ""
    doc_type: str = ""
    similarity: float = 0.0
    via: str = ""


class GraphExpander:
    def __init__(self, config):
        self.config = config
        self._driver = None

    async def expand(self, doc_ids, min_score=0.7, limit=10):
        if not doc_ids:
            return []

        driver = self._get_driver()
        query = self.build_cypher_query(doc_ids, min_score, limit)

        try:
            with driver.session() as session:
                result = session.run(
                    query,
                    top_doc_ids=doc_ids,
                    min_score=min_score,
                    limit=limit,
                )
                records = [dict(r) for r in result]
                return self.parse_results(records)
        except Exception as e:
            logger.error("Neo4j expansion failed: %s", e)
            return []

    @staticmethod
    def build_cypher_query(doc_ids, min_score=0.7, limit=10):
        return """
        MATCH (d:Document)-[r:SIMILAR_TO]-(neighbor:Document)
        WHERE d.doc_id IN $top_doc_ids
          AND NOT neighbor.doc_id IN $top_doc_ids
          AND r.score >= $min_score
        RETURN neighbor.doc_id AS doc_id,
               neighbor.file_name AS file_name,
               neighbor.doc_type AS doc_type,
               r.score AS score,
               d.doc_id AS via
        ORDER BY r.score DESC
        LIMIT $limit
        """

    @staticmethod
    def parse_results(records):
        return [
            RelatedDoc(
                doc_id=r["doc_id"],
                file_name=r.get("file_name", ""),
                doc_type=r.get("doc_type", ""),
                similarity=r.get("score", 0.0),
                via=r.get("via", ""),
            )
            for r in records
        ]

    def _get_driver(self):
        if self._driver is None:
            from neo4j import GraphDatabase

            cfg = self.config["neo4j"]
            self._driver = GraphDatabase.driver(
                cfg["uri"], auth=(cfg["user"], cfg["password"])
            )
        return self._driver
