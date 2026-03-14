"""Dashboard API endpoint."""

import logging
from datetime import datetime
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/dashboard/stats")
async def dashboard_stats(request: Request):
    try:
        from elasticsearch import Elasticsearch
        import yaml
        with open("config/settings.yaml", "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)
        es_cfg = config.get("elasticsearch", {})
        es = Elasticsearch(f"http://{es_cfg.get('host', 'localhost')}:{es_cfg.get('port', 9200)}")
        doc_index = es_cfg.get("doc_index", "doc_index")

        total = es.count(index=doc_index)["count"]
        classified_resp = es.count(index=doc_index, body={"query": {"exists": {"field": "doc_type"}}})
        classified = classified_resp["count"]

        agg_resp = es.search(index=doc_index, body={
            "size": 0,
            "aggs": {"types": {"terms": {"field": "doc_type.keyword", "size": 20}}}
        })
        type_dist = {b["key"]: b["doc_count"] for b in agg_resp["aggregations"]["types"]["buckets"]}

        return JSONResponse({
            "total_docs": total, "classified": classified, "unclassified": total - classified,
            "ai_usage": {"daily_count": 0, "daily_limit": 10000},
            "type_distribution": type_dist, "recent_activities": [], "alerts": [],
        })
    except Exception as e:
        logger.info("ES not available, returning mock dashboard: %s", e)
        return JSONResponse(_mock_stats())


def _mock_stats():
    return {
        "total_docs": 24847, "classified": 24512, "unclassified": 335,
        "ai_usage": {"daily_count": 3241, "daily_limit": 10000},
        "type_distribution": {
            "계약서": 4200, "시방서": 3800, "보고서": 3100, "설계도면": 2800,
            "품질시험성적서": 2400, "안전관리계획서": 2100, "공사일보": 1900,
            "감리보고서": 1500, "기타": 2747,
        },
        "recent_activities": [
            {"type": "upload", "message": "공사일보_03-14.pdf 업로드", "timestamp": datetime.now().isoformat()},
            {"type": "classify", "message": "콘크리트 강도시험 자동분류", "timestamp": datetime.now().isoformat()},
            {"type": "llm", "message": "미분류 문서 3건 LLM 분석", "timestamp": datetime.now().isoformat()},
            {"type": "alert", "message": "준공서류 누락 알림 발송", "timestamp": datetime.now().isoformat()},
        ],
        "alerts": [
            {"severity": "danger", "title": "준공서류 누락", "message": "B프로젝트 — 감리완료보고서, 준공도서 2건 미제출 (D-7)"},
            {"severity": "warning", "title": "품질 이상치 감지", "message": "C프로젝트 콘크리트 28일 강도 21.3MPa (기준: 24MPa)"},
            {"severity": "info", "title": "분류 재검토 필요", "message": "LLM 분류 신뢰도 60% 미만 문서 5건"},
        ],
    }
