import pytest
from fastapi.testclient import TestClient
from api.chat import router
from api.session import SessionStore
from fastapi import FastAPI

app = FastAPI()
session_store = SessionStore()
app.include_router(router)
app.state.session = session_store


@pytest.fixture(autouse=True)
def reset_session():
    session_store._conversations.clear()
    yield


def test_list_conversations_empty():
    client = TestClient(app)
    resp = client.get("/api/conversations")
    assert resp.status_code == 200
    assert resp.json() == []


def test_create_and_list_conversation():
    client = TestClient(app)
    session_store.create_conversation("테스트 대화")
    resp = client.get("/api/conversations")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["title"] == "테스트 대화"


def test_get_messages_empty():
    client = TestClient(app)
    conv = session_store.create_conversation()
    resp = client.get(f"/api/conversations/{conv['id']}/messages")
    assert resp.status_code == 200
    assert resp.json() == []


def test_delete_conversation():
    client = TestClient(app)
    conv = session_store.create_conversation()
    resp = client.delete(f"/api/conversations/{conv['id']}")
    assert resp.status_code == 200
    assert resp.json()["deleted"] is True
    assert session_store.list_conversations() == []
