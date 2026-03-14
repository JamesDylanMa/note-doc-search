"""Graph API endpoint."""

import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/graph/{doc_id}")
async def get_graph(doc_id: str, request: Request):
    try:
        from neo4j import GraphDatabase
        import yaml
        with open("config/settings.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        neo_cfg = config.get("neo4j", {})
        driver = GraphDatabase.driver(neo_cfg["uri"], auth=(neo_cfg["user"], neo_cfg["password"]))
        with driver.session() as neo_session:
            result = neo_session.run(
                "MATCH (a:Document {doc_id: $doc_id})-[r:SIMILAR_TO]-(b:Document) "
                "RETURN a, b, r.score AS similarity ORDER BY similarity DESC LIMIT 20",
                doc_id=doc_id,
            )
            nodes = [{"id": doc_id, "name": doc_id, "doc_type": "", "confidence": 1.0}]
            edges = []
            seen = {doc_id}
            for record in result:
                b = record["b"]
                bid = b.get("doc_id", str(b.id))
                if bid not in seen:
                    nodes.append({"id": bid, "name": b.get("file_name", bid),
                                  "doc_type": b.get("doc_type", ""), "confidence": b.get("confidence", 0)})
                    seen.add(bid)
                edges.append({"source": doc_id, "target": bid, "similarity": record["similarity"]})
            driver.close()
            return JSONResponse({"nodes": nodes, "edges": edges})
    except Exception as e:
        logger.info("Neo4j not available, returning mock graph: %s", e)
        return JSONResponse(_mock_graph(doc_id))


def _mock_graph(doc_id: str):
    related = [
        {"id": "doc-시방서-001", "name": "시방서_토목", "doc_type": "시방서", "confidence": 0.92},
        {"id": "doc-착공-001", "name": "착공신고서", "doc_type": "착공신고서", "confidence": 0.88},
        {"id": "doc-기성-001", "name": "기성신청서_1차", "doc_type": "기성신청서", "confidence": 0.85},
        {"id": "doc-하도급-001", "name": "하도급계약서", "doc_type": "공사도급계약서", "confidence": 0.90},
        {"id": "doc-품질-001", "name": "품질관리계획서", "doc_type": "품질관리계획서", "confidence": 0.87},
        {"id": "doc-안전-001", "name": "안전관리계획서", "doc_type": "안전관리계획서", "confidence": 0.84},
        {"id": "doc-설변-001", "name": "설계변경서_1차", "doc_type": "설계변경서", "confidence": 0.80},
    ]
    nodes = [{"id": doc_id, "name": "A프로젝트 공사도급계약서", "doc_type": "계약서", "confidence": 0.95}] + related
    edges = [{"source": doc_id, "target": r["id"], "similarity": round(r["confidence"] * 0.9, 2)} for r in related]
    return {"nodes": nodes, "edges": edges}
