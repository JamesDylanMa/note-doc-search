"""
E2E 검증 스크립트.
사전 조건: docker-compose up -d, python scripts/init_infra.py, uvicorn api.main:app
"""
from __future__ import annotations

import requests
import time
import sys

BASE_URL = "http://localhost:8000"


def test_health():
    resp = requests.get("{}/health".format(BASE_URL))
    assert resp.status_code == 200, "Health check failed: {}".format(resp.text)
    print("[PASS] Health check")


def test_ingest():
    with open("sample_data/docs/sample_report.txt", "rb") as f:
        resp = requests.post(
            "{}/ingest".format(BASE_URL),
            files={"file": ("sample_report.txt", f)},
        )
    assert resp.status_code == 200, "Ingest failed: {}".format(resp.text)
    data = resp.json()
    print(
        "[PASS] Ingest: doc_id={}, type={}, method={}, chunks={}".format(
            data["doc_id"], data["doc_type"], data["classify_method"], data["chunk_count"]
        )
    )
    return data["doc_id"]


def test_search(query):
    resp = requests.post(
        "{}/search".format(BASE_URL), json={"query": query}
    )
    assert resp.status_code == 200, "Search failed: {}".format(resp.text)
    data = resp.json()
    print(
        "[PASS] Search '{}': {} hits in {}ms".format(
            query, data["total_hits"], data["took_ms"]
        )
    )
    for r in data["results"][:3]:
        print("  - {} (score={}): {}...".format(r["doc_id"], r["score"], r["text"][:60]))
    return data


if __name__ == "__main__":
    test_health()
    time.sleep(1)
    doc_id = test_ingest()
    time.sleep(2)
    test_search("A프로젝트 보고서")
    test_search("납기 일정")
    print("\n[ALL PASSED] E2E tests completed successfully")
