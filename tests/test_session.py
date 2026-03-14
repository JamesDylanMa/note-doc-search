from api.session import SessionStore


def test_create_conversation():
    store = SessionStore()
    conv = store.create_conversation()
    assert conv["id"]
    assert conv["title"] == "새 대화"
    assert conv["messages"] == []


def test_list_conversations():
    store = SessionStore()
    store.create_conversation()
    store.create_conversation()
    convs = store.list_conversations()
    assert len(convs) == 2


def test_add_message():
    store = SessionStore()
    conv = store.create_conversation()
    store.add_message(conv["id"], "user", "Hello")
    msgs = store.get_messages(conv["id"])
    assert len(msgs) == 1
    assert msgs[0]["role"] == "user"
    assert msgs[0]["content"] == "Hello"


def test_delete_conversation():
    store = SessionStore()
    conv = store.create_conversation()
    store.delete_conversation(conv["id"])
    assert store.list_conversations() == []


def test_create_workspace():
    store = SessionStore()
    ws = store.create_workspace("테스트", ["doc1", "doc2"])
    assert ws["name"] == "테스트"
    assert ws["document_ids"] == ["doc1", "doc2"]


def test_list_workspaces():
    store = SessionStore()
    store.create_workspace("WS1", ["doc1"])
    store.create_workspace("WS2", ["doc2"])
    wss = store.list_workspaces()
    assert len(wss) == 2


def test_update_workspace_docs():
    store = SessionStore()
    ws = store.create_workspace("WS", ["doc1"])
    store.update_workspace_docs(ws["workspace_id"], add=["doc2"], remove=["doc1"])
    updated = store.get_workspace(ws["workspace_id"])
    assert "doc2" in updated["document_ids"]
    assert "doc1" not in updated["document_ids"]


def test_delete_workspace():
    store = SessionStore()
    ws = store.create_workspace("WS", ["doc1"])
    store.delete_workspace(ws["workspace_id"])
    assert store.list_workspaces() == []
