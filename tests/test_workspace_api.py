import pytest
from fastapi.testclient import TestClient
from api.workspace import router
from api.session import SessionStore
from fastapi import FastAPI

app = FastAPI()
session_store = SessionStore()
app.include_router(router)
app.state.session = session_store


@pytest.fixture(autouse=True)
def reset():
    session_store._workspaces.clear()
    yield


def test_list_workspaces_empty():
    client = TestClient(app)
    resp = client.get("/api/workspaces")
    assert resp.status_code == 200
    assert resp.json() == []


def test_create_workspace():
    client = TestClient(app)
    resp = client.post("/api/workspace", json={"name": "테스트", "document_ids": ["doc1"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "테스트"
    assert "workspace_id" in data


def test_patch_workspace():
    client = TestClient(app)
    ws = session_store.create_workspace("WS", ["doc1"])
    resp = client.patch(f"/api/workspace/{ws['workspace_id']}",
                        json={"add_document_ids": ["doc2"], "remove_document_ids": ["doc1"]})
    assert resp.status_code == 200
    assert "doc2" in [d for d in resp.json()["document_ids"]]


def test_delete_workspace():
    client = TestClient(app)
    ws = session_store.create_workspace("WS", ["doc1"])
    resp = client.delete(f"/api/workspace/{ws['workspace_id']}")
    assert resp.status_code == 200
    assert resp.json()["deleted"] is True
