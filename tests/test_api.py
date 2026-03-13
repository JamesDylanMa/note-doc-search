import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from api.main import app
    return TestClient(app)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_search_endpoint_requires_query(client):
    resp = client.post("/search", json={})
    assert resp.status_code == 422


def test_search_endpoint_accepts_valid_query(client):
    import asyncio

    async def mock_execute_search(req):
        return {
            "query": "테스트",
            "total_hits": 0,
            "took_ms": 10,
            "results": [],
            "related_documents": [],
        }

    with patch("api.main.execute_search", side_effect=mock_execute_search):
        resp = client.post("/search", json={"query": "테스트"})
        assert resp.status_code == 200
        assert "results" in resp.json()
