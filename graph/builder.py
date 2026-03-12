from __future__ import annotations

import logging
from graph.similarity import keyword_similarity_batch

logger = logging.getLogger(__name__)

MAX_EDGES_PER_DOC = 50


class GraphBuilder:
    def __init__(self, config):
        self.config = config
        self._driver = None

    def build_edges(self, doc_keywords, doc_types):
        """같은 doc_type 내에서만 유사도 계산 후 Neo4j에 엣지 생성."""
        type_groups = {}
        for doc_id, keywords in doc_keywords.items():
            dt = doc_types.get(doc_id, "unknown")
            if dt not in type_groups:
                type_groups[dt] = {}
            type_groups[dt][doc_id] = keywords

        threshold = self.config.get("similarity", {}).get("jaccard_threshold", 0.6)
        all_edges = []

        for doc_type, group in type_groups.items():
            edges = keyword_similarity_batch(group, threshold=threshold)
            all_edges.extend(edges)
            logger.info(
                "Type '%s': %d edges from %d docs", doc_type, len(edges), len(group)
            )

        # 문서당 max_edges 제한
        edge_count = {}
        filtered_edges = []
        for id_a, id_b, score in sorted(all_edges, key=lambda x: -x[2]):
            count_a = edge_count.get(id_a, 0)
            count_b = edge_count.get(id_b, 0)
            if count_a < MAX_EDGES_PER_DOC and count_b < MAX_EDGES_PER_DOC:
                filtered_edges.append((id_a, id_b, score))
                edge_count[id_a] = count_a + 1
                edge_count[id_b] = count_b + 1

        self._insert_edges(filtered_edges)
        logger.info("Total edges inserted: %d", len(filtered_edges))

    def _insert_edges(self, edges):
        driver = self._get_driver()
        query = """
        UNWIND $edges AS edge
        MATCH (a:Document {doc_id: edge.source})
        MATCH (b:Document {doc_id: edge.target})
        MERGE (a)-[r:SIMILAR_TO]-(b)
        SET r.score = edge.score, r.method = 'keyword'
        """
        batch_size = 1000
        with driver.session() as session:
            for i in range(0, len(edges), batch_size):
                batch = [
                    {"source": e[0], "target": e[1], "score": e[2]}
                    for e in edges[i : i + batch_size]
                ]
                session.run(query, edges=batch)

    def _get_driver(self):
        if self._driver is None:
            from neo4j import GraphDatabase

            cfg = self.config["neo4j"]
            self._driver = GraphDatabase.driver(
                cfg["uri"], auth=(cfg["user"], cfg["password"])
            )
        return self._driver
