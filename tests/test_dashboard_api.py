from fastapi.testclient import TestClient
from api.dashboard import router
from fastapi import FastAPI

app = FastAPI()
app.include_router(router)


def test_dashboard_stats():
    client = TestClient(app)
    resp = client.get("/api/dashboard/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_docs" in data
    assert "classified" in data
    assert "type_distribution" in data
    assert "recent_activities" in data
    assert "alerts" in data
