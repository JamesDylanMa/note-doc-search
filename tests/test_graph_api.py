from fastapi.testclient import TestClient
from api.graph_api import router
from fastapi import FastAPI

app = FastAPI()
app.include_router(router)


def test_graph_returns_nodes_and_edges():
    client = TestClient(app)
    resp = client.get("/api/graph/doc-001")
    assert resp.status_code == 200
    data = resp.json()
    assert "nodes" in data
    assert "edges" in data
    assert len(data["nodes"]) > 0
    assert data["nodes"][0]["id"] == "doc-001"


def test_graph_edges_reference_valid_nodes():
    client = TestClient(app)
    resp = client.get("/api/graph/doc-001")
    data = resp.json()
    node_ids = {n["id"] for n in data["nodes"]}
    for edge in data["edges"]:
        assert edge["source"] in node_ids
        assert edge["target"] in node_ids
