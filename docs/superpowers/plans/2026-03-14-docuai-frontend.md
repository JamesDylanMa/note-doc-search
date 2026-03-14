# DocuAI Frontend Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Vue 3 SPA frontend + Python backend extensions for an AI-powered document search platform with chat, workspace (NotebookLM-style), graph visualization, and dashboard modes.

**Architecture:** Vue 3 + Vite frontend communicates with FastAPI backend via REST + SSE. LLM Router routes requests to Ollama (primary) or Claude API (fallback). Existing ES/Milvus/Neo4j backends are reused for search, vectors, and graph.

**Tech Stack:** Vue 3 (Composition API), Vite, Pinia, Vue Router 4, D3.js, Chart.js, axios, marked.js | FastAPI, Ollama, Anthropic SDK, SSE (sse-starlette)

**Spec:** `docs/superpowers/specs/2026-03-14-docuai-frontend-design.md`

---

## File Map

### Backend (Python) — New/Modified

| File | Responsibility |
|------|---------------|
| `llm/router.py` (NEW) | LLM Router: Ollama-first, Claude-fallback, streaming |
| `llm/ollama_client.py` (NEW) | Ollama HTTP client with streaming |
| `api/chat.py` (NEW) | /api/chat SSE endpoint, conversation CRUD |
| `api/workspace.py` (NEW) | /api/workspace CRUD + context query |
| `api/dashboard.py` (NEW) | /api/dashboard/stats endpoint |
| `api/graph_api.py` (NEW) | /api/graph/{doc_id} endpoint |
| `api/session.py` (NEW) | In-memory session store (conversations, workspaces) |
| `api/main.py` (MODIFY) | Mount new routers, add CORS, static files |
| `config/settings.yaml` (MODIFY) | Add ollama + frontend config sections |
| `tests/test_llm_router.py` (NEW) | LLM Router tests |
| `tests/test_chat_api.py` (NEW) | Chat API tests |
| `tests/test_workspace_api.py` (NEW) | Workspace API tests |
| `tests/test_dashboard_api.py` (NEW) | Dashboard API tests |

### Frontend (Vue 3) — All New

| File | Responsibility |
|------|---------------|
| `frontend/package.json` | Dependencies |
| `frontend/vite.config.js` | Vite config with API proxy |
| `frontend/index.html` | Entry HTML with Noto Sans KR |
| `frontend/src/main.js` | Vue app bootstrap |
| `frontend/src/App.vue` | Root layout: sidebar + router-view + panel |
| `frontend/src/router/index.js` | Routes: /chat, /workspace/:id, /dashboard |
| `frontend/src/stores/chat.js` | Chat state (Pinia) |
| `frontend/src/stores/workspace.js` | Workspace state (Pinia) |
| `frontend/src/stores/dashboard.js` | Dashboard state (Pinia) |
| `frontend/src/stores/ui.js` | UI state (panel, sidebar) |
| `frontend/src/api/client.js` | Axios instance + API functions |
| `frontend/src/assets/styles.css` | Global CSS variables + base styles |
| `frontend/src/components/layout/AppSidebar.vue` | Sidebar component |
| `frontend/src/components/layout/DetailPanel.vue` | Right slide panel |
| `frontend/src/components/layout/ModeTab.vue` | Bottom mode tabs |
| `frontend/src/components/chat/ChatView.vue` | Chat mode main view |
| `frontend/src/components/chat/MessageList.vue` | Message list (scroll) |
| `frontend/src/components/chat/MessageBubble.vue` | Single message bubble |
| `frontend/src/components/chat/SearchResultCard.vue` | Inline search result |
| `frontend/src/components/chat/ChatInput.vue` | Input bar |
| `frontend/src/components/workspace/WorkspaceView.vue` | Workspace mode |
| `frontend/src/components/workspace/SourceDocList.vue` | Source doc sidebar |
| `frontend/src/components/workspace/QuickActions.vue` | Preset action buttons |
| `frontend/src/components/workspace/ContextBanner.vue` | Mode banner |
| `frontend/src/components/dashboard/DashboardView.vue` | Dashboard mode |
| `frontend/src/components/dashboard/KpiCards.vue` | KPI stat cards |
| `frontend/src/components/dashboard/TypeChart.vue` | Doc type bar chart |
| `frontend/src/components/dashboard/ActivityFeed.vue` | Recent activity |
| `frontend/src/components/dashboard/AlertCards.vue` | Alert cards |
| `frontend/src/components/graph/GraphView.vue` | D3.js graph |
| `frontend/src/components/common/MarkdownRenderer.vue` | Markdown render |
| `frontend/src/components/common/DocTypeBadge.vue` | Doc type badge |

---

## Chunk 1: Backend — LLM Router + Ollama Client

### Task 1: Update settings.yaml with Ollama config

**Files:**
- Modify: `config/settings.yaml`

- [ ] **Step 1: Add ollama and llm_router sections to settings.yaml**

```yaml
# Add after existing llm section:

ollama:
  base_url: "http://localhost:11434"
  model: "llama3"
  timeout: 30

llm_router:
  strategy: "ollama_first"  # ollama_first | claude_only | ollama_only
```

- [ ] **Step 2: Commit**

```bash
git add config/settings.yaml
git commit -m "config: add ollama and llm_router settings"
```

### Task 2: Ollama streaming client

**Files:**
- Create: `llm/ollama_client.py`
- Test: `tests/test_ollama_client.py`

- [ ] **Step 1: Write tests for Ollama client**

```python
# tests/test_ollama_client.py
import pytest
from unittest.mock import patch, MagicMock
from llm.ollama_client import OllamaClient


def test_build_request_body():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    body = client._build_request_body("Hello", [{"role": "user", "content": "Hi"}])
    assert body["model"] == "llama3"
    assert body["stream"] is True
    assert len(body["messages"]) == 2  # system + history


def test_build_request_body_with_system_prompt():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    body = client._build_request_body("Hello", [], system_prompt="You are helpful")
    assert body["messages"][0]["role"] == "system"
    assert body["messages"][0]["content"] == "You are helpful"


def test_parse_stream_line():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    line = '{"message": {"content": "Hello"}, "done": false}'
    content, done = client._parse_stream_line(line)
    assert content == "Hello"
    assert done is False


def test_parse_stream_line_done():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    line = '{"message": {"content": ""}, "done": true}'
    content, done = client._parse_stream_line(line)
    assert done is True


def test_health_check_url():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    assert client._health_url == "http://localhost:11434/api/tags"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_ollama_client.py -v`
Expected: FAIL — module not found

- [ ] **Step 3: Implement OllamaClient**

```python
# llm/ollama_client.py
"""Ollama HTTP client with streaming support."""

import json
import logging
from typing import AsyncIterator, List, Dict, Optional

import httpx

logger = logging.getLogger(__name__)


class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._health_url = f"{self.base_url}/api/tags"
        self._chat_url = f"{self.base_url}/api/chat"

    def _build_request_body(
        self,
        message: str,
        history: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> dict:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.extend(history)
        messages.append({"role": "user", "content": message})
        return {"model": self.model, "messages": messages, "stream": True}

    def _parse_stream_line(self, line: str):
        data = json.loads(line)
        content = data.get("message", {}).get("content", "")
        done = data.get("done", False)
        return content, done

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(self._health_url)
                return resp.status_code == 200
        except Exception:
            return False

    async def stream_chat(
        self,
        message: str,
        history: List[Dict[str, str]] = None,
        system_prompt: Optional[str] = None,
    ) -> AsyncIterator[str]:
        body = self._build_request_body(message, history or [], system_prompt)
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", self._chat_url, json=body) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line.strip():
                        continue
                    content, done = self._parse_stream_line(line)
                    if content:
                        yield content
                    if done:
                        break

    async def chat(
        self,
        message: str,
        history: List[Dict[str, str]] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        chunks = []
        async for chunk in self.stream_chat(message, history, system_prompt):
            chunks.append(chunk)
        return "".join(chunks)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_ollama_client.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add llm/ollama_client.py tests/test_ollama_client.py
git commit -m "feat: add Ollama streaming client"
```

### Task 3: LLM Router (Ollama → Claude fallback)

**Files:**
- Create: `llm/router.py`
- Test: `tests/test_llm_router.py`

- [ ] **Step 1: Write tests for LLM Router**

```python
# tests/test_llm_router.py
import pytest
from llm.router import LLMRouter


def test_router_init_ollama_first():
    router = LLMRouter(strategy="ollama_first")
    assert router.strategy == "ollama_first"


def test_router_init_claude_only():
    router = LLMRouter(strategy="claude_only")
    assert router.strategy == "claude_only"


def test_router_init_ollama_only():
    router = LLMRouter(strategy="ollama_only")
    assert router.strategy == "ollama_only"


def test_router_invalid_strategy():
    with pytest.raises(ValueError):
        LLMRouter(strategy="invalid")


def test_router_build_system_prompt_search():
    router = LLMRouter(strategy="ollama_first")
    prompt = router._build_system_prompt(search_results=[{"title": "test"}])
    assert "검색 결과" in prompt
    assert "test" in prompt


def test_router_build_system_prompt_no_results():
    router = LLMRouter(strategy="ollama_first")
    prompt = router._build_system_prompt()
    assert "건설 문서" in prompt
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_llm_router.py -v`
Expected: FAIL

- [ ] **Step 3: Implement LLM Router**

```python
# llm/router.py
"""LLM Router: Ollama-first with Claude API fallback."""

import json
import logging
from typing import AsyncIterator, List, Dict, Optional

import yaml

from llm.ollama_client import OllamaClient

logger = logging.getLogger(__name__)

VALID_STRATEGIES = ("ollama_first", "claude_only", "ollama_only")


class LLMRouter:
    def __init__(self, strategy: str = "ollama_first", config: dict = None):
        if strategy not in VALID_STRATEGIES:
            raise ValueError(f"Invalid strategy: {strategy}. Must be one of {VALID_STRATEGIES}")
        self.strategy = strategy
        self._config = config or self._load_config()
        ollama_cfg = self._config.get("ollama", {})
        self._ollama = OllamaClient(
            base_url=ollama_cfg.get("base_url", "http://localhost:11434"),
            model=ollama_cfg.get("model", "llama3"),
            timeout=ollama_cfg.get("timeout", 30),
        )
        self._claude_client = None

    def _load_config(self) -> dict:
        try:
            with open("config/settings.yaml", "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return {}

    def _get_claude_client(self):
        if self._claude_client is None:
            import anthropic
            self._claude_client = anthropic.AsyncAnthropic()
        return self._claude_client

    def _build_system_prompt(self, search_results: list = None, sources: list = None) -> str:
        base = "당신은 건설 문서 분석 AI 어시스턴트입니다. 한국어로 답변하세요."
        if search_results:
            results_text = json.dumps(search_results, ensure_ascii=False, indent=2)
            base += f"\n\n아래는 사용자 질문에 대한 검색 결과입니다:\n{results_text}"
        if sources:
            sources_text = json.dumps(sources, ensure_ascii=False, indent=2)
            base += f"\n\n아래는 워크스페이스 소스 문서 내용입니다:\n{sources_text}"
        return base

    async def stream(
        self,
        message: str,
        history: List[Dict[str, str]] = None,
        search_results: list = None,
        sources: list = None,
    ) -> AsyncIterator[str]:
        system_prompt = self._build_system_prompt(search_results, sources)
        history = history or []

        if self.strategy == "claude_only":
            async for chunk in self._stream_claude(message, history, system_prompt):
                yield chunk
            return

        if self.strategy == "ollama_only":
            async for chunk in self._ollama.stream_chat(message, history, system_prompt):
                yield chunk
            return

        # ollama_first: try Ollama, fallback to Claude
        if await self._ollama.is_available():
            try:
                async for chunk in self._ollama.stream_chat(message, history, system_prompt):
                    yield chunk
                return
            except Exception as e:
                logger.warning("Ollama streaming failed, falling back to Claude: %s", e)

        logger.info("Falling back to Claude API")
        async for chunk in self._stream_claude(message, history, system_prompt):
            yield chunk

    async def _stream_claude(
        self, message: str, history: List[Dict[str, str]], system_prompt: str
    ) -> AsyncIterator[str]:
        client = self._get_claude_client()
        model = self._config.get("llm", {}).get("model", "claude-sonnet-4-20250514")
        messages = list(history) + [{"role": "user", "content": message}]
        async with client.messages.stream(
            model=model,
            max_tokens=4096,
            system=system_prompt,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                yield text
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_llm_router.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add llm/router.py tests/test_llm_router.py
git commit -m "feat: add LLM Router with Ollama-first Claude-fallback"
```

---

## Chunk 2: Backend — Session Store + API Endpoints

### Task 4: In-memory session store

**Files:**
- Create: `api/session.py`
- Test: `tests/test_session.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_session.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_session.py -v`
Expected: FAIL

- [ ] **Step 3: Implement session store**

```python
# api/session.py
"""In-memory session store for conversations and workspaces."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional


class SessionStore:
    def __init__(self):
        self._conversations: Dict[str, dict] = {}
        self._workspaces: Dict[str, dict] = {}

    # --- Conversations ---

    def create_conversation(self, title: str = "새 대화") -> dict:
        cid = str(uuid.uuid4())[:8]
        conv = {
            "id": cid,
            "title": title,
            "messages": [],
            "updated_at": datetime.now().isoformat(),
        }
        self._conversations[cid] = conv
        return conv

    def list_conversations(self) -> List[dict]:
        return [
            {"id": c["id"], "title": c["title"], "updated_at": c["updated_at"], "message_count": len(c["messages"])}
            for c in sorted(self._conversations.values(), key=lambda x: x["updated_at"], reverse=True)
        ]

    def get_messages(self, conversation_id: str) -> List[dict]:
        conv = self._conversations.get(conversation_id)
        if not conv:
            return []
        return conv["messages"]

    def add_message(self, conversation_id: str, role: str, content: str, **extra) -> dict:
        conv = self._conversations.get(conversation_id)
        if not conv:
            raise KeyError(f"Conversation {conversation_id} not found")
        msg = {"role": role, "content": content, "created_at": datetime.now().isoformat(), **extra}
        conv["messages"].append(msg)
        conv["updated_at"] = datetime.now().isoformat()
        # Auto-title from first user message
        if role == "user" and len(conv["messages"]) == 1:
            conv["title"] = content[:30] + ("..." if len(content) > 30 else "")
        return msg

    def delete_conversation(self, conversation_id: str):
        self._conversations.pop(conversation_id, None)

    def get_history(self, conversation_id: str) -> List[Dict[str, str]]:
        msgs = self.get_messages(conversation_id)
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

    # --- Workspaces ---

    def create_workspace(self, name: str, document_ids: List[str]) -> dict:
        wid = str(uuid.uuid4())[:8]
        ws = {
            "workspace_id": wid,
            "name": name,
            "document_ids": list(document_ids),
            "messages": [],
            "updated_at": datetime.now().isoformat(),
        }
        self._workspaces[wid] = ws
        return ws

    def list_workspaces(self) -> List[dict]:
        return [
            {"workspace_id": w["workspace_id"], "name": w["name"],
             "document_count": len(w["document_ids"]), "updated_at": w["updated_at"]}
            for w in sorted(self._workspaces.values(), key=lambda x: x["updated_at"], reverse=True)
        ]

    def get_workspace(self, workspace_id: str) -> Optional[dict]:
        return self._workspaces.get(workspace_id)

    def update_workspace_docs(self, workspace_id: str, add: List[str] = None, remove: List[str] = None):
        ws = self._workspaces.get(workspace_id)
        if not ws:
            raise KeyError(f"Workspace {workspace_id} not found")
        if remove:
            ws["document_ids"] = [d for d in ws["document_ids"] if d not in remove]
        if add:
            for doc_id in add:
                if doc_id not in ws["document_ids"]:
                    ws["document_ids"].append(doc_id)
        ws["updated_at"] = datetime.now().isoformat()

    def delete_workspace(self, workspace_id: str):
        self._workspaces.pop(workspace_id, None)

    def add_workspace_message(self, workspace_id: str, role: str, content: str, **extra) -> dict:
        ws = self._workspaces.get(workspace_id)
        if not ws:
            raise KeyError(f"Workspace {workspace_id} not found")
        msg = {"role": role, "content": content, "created_at": datetime.now().isoformat(), **extra}
        ws["messages"].append(msg)
        ws["updated_at"] = datetime.now().isoformat()
        return msg

    def get_workspace_history(self, workspace_id: str) -> List[Dict[str, str]]:
        ws = self._workspaces.get(workspace_id)
        if not ws:
            return []
        return [{"role": m["role"], "content": m["content"]} for m in ws["messages"]]
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_session.py -v`
Expected: 8 passed

- [ ] **Step 5: Commit**

```bash
git add api/session.py tests/test_session.py
git commit -m "feat: add in-memory session store for conversations and workspaces"
```

### Task 5: Chat API endpoint

**Files:**
- Create: `api/chat.py`
- Test: `tests/test_chat_api.py`

- [ ] **Step 1: Write tests**

```python
# tests/test_chat_api.py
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_chat_api.py -v`
Expected: FAIL

- [ ] **Step 3: Implement chat API**

```python
# api/chat.py
"""Chat API endpoints with SSE streaming."""

import json
import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/conversations")
async def list_conversations(request: Request):
    session = request.app.state.session
    return JSONResponse(session.list_conversations())


@router.get("/api/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str, request: Request):
    session = request.app.state.session
    return JSONResponse(session.get_messages(conversation_id))


@router.delete("/api/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, request: Request):
    session = request.app.state.session
    session.delete_conversation(conversation_id)
    return JSONResponse({"deleted": True})


@router.post("/api/chat")
async def chat(request: Request):
    body = await request.json()
    message = body.get("message", "")
    conversation_id = body.get("conversation_id")
    session = request.app.state.session
    llm_router = request.app.state.llm_router
    searcher = getattr(request.app.state, "searcher", None)

    # Create or get conversation
    is_new = False
    if not conversation_id:
        conv = session.create_conversation()
        conversation_id = conv["id"]
        is_new = True

    # Save user message
    session.add_message(conversation_id, "user", message)

    async def event_generator():
        # Send conversation ID if new
        if is_new:
            yield {"data": json.dumps({"type": "conversation_id", "id": conversation_id})}

        # Search for relevant documents
        search_results = []
        related_docs = []
        if searcher:
            try:
                from search.query_analyzer import QueryAnalyzer
                analyzer = QueryAnalyzer()
                parsed = analyzer.analyze(message)
                results = await searcher.search(parsed)
                search_results = [
                    {"doc_id": r.get("doc_id", ""), "title": r.get("file_name", ""),
                     "doc_type": r.get("doc_type", ""), "confidence": r.get("confidence", 0),
                     "snippet": r.get("text", "")[:200], "highlight": r.get("highlight", "")}
                    for r in results.get("results", [])[:5]
                ]
                related_docs = [
                    {"doc_id": r.get("doc_id", ""), "title": r.get("file_name", ""),
                     "doc_type": r.get("doc_type", ""), "similarity": r.get("similarity", 0)}
                    for r in results.get("related", [])[:5]
                ]
            except Exception as e:
                logger.warning("Search failed: %s", e)

        if search_results:
            yield {"data": json.dumps({"type": "search_results", "results": search_results}, ensure_ascii=False)}
        if related_docs:
            yield {"data": json.dumps({"type": "related_docs", "docs": related_docs}, ensure_ascii=False)}

        # Stream LLM response
        history = session.get_history(conversation_id)[:-1]  # exclude current message
        full_response = []
        try:
            async for chunk in llm_router.stream(message, history, search_results=search_results):
                full_response.append(chunk)
                yield {"data": json.dumps({"type": "text", "content": chunk}, ensure_ascii=False)}
        except Exception as e:
            logger.error("LLM streaming failed: %s", e)
            yield {"data": json.dumps({"type": "text", "content": f"죄송합니다. AI 응답 생성 중 오류가 발생했습니다: {str(e)}"})}

        # Save assistant message
        session.add_message(conversation_id, "assistant", "".join(full_response),
                           search_results=search_results or None)

        yield {"data": json.dumps({"type": "done"})}

    return EventSourceResponse(event_generator())
```

- [ ] **Step 4: Install sse-starlette dependency**

Run: `pip install sse-starlette httpx`
Add to requirements.txt: `sse-starlette>=2.0.0` and `httpx>=0.27.0`

- [ ] **Step 5: Run tests**

Run: `python -m pytest tests/test_chat_api.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add api/chat.py tests/test_chat_api.py requirements.txt
git commit -m "feat: add chat API with SSE streaming and conversation CRUD"
```

### Task 6: Workspace + Dashboard + Graph API endpoints

**Files:**
- Create: `api/workspace.py`, `api/dashboard.py`, `api/graph_api.py`
- Test: `tests/test_workspace_api.py`, `tests/test_dashboard_api.py`

- [ ] **Step 1: Write workspace API tests**

```python
# tests/test_workspace_api.py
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
```

- [ ] **Step 2: Write dashboard API test**

```python
# tests/test_dashboard_api.py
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
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `python -m pytest tests/test_workspace_api.py tests/test_dashboard_api.py -v`
Expected: FAIL

- [ ] **Step 4: Implement workspace API**

```python
# api/workspace.py
"""Workspace API endpoints."""

import json
import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/workspaces")
async def list_workspaces(request: Request):
    session = request.app.state.session
    return JSONResponse(session.list_workspaces())


@router.post("/api/workspace")
async def create_workspace(request: Request):
    body = await request.json()
    session = request.app.state.session
    ws = session.create_workspace(body["name"], body.get("document_ids", []))
    return JSONResponse(ws)


@router.patch("/api/workspace/{workspace_id}")
async def patch_workspace(workspace_id: str, request: Request):
    body = await request.json()
    session = request.app.state.session
    session.update_workspace_docs(
        workspace_id,
        add=body.get("add_document_ids", []),
        remove=body.get("remove_document_ids", []),
    )
    ws = session.get_workspace(workspace_id)
    return JSONResponse(ws)


@router.delete("/api/workspace/{workspace_id}")
async def delete_workspace(workspace_id: str, request: Request):
    session = request.app.state.session
    session.delete_workspace(workspace_id)
    return JSONResponse({"deleted": True})


@router.post("/api/workspace/{workspace_id}/query")
async def workspace_query(workspace_id: str, request: Request):
    body = await request.json()
    message = body.get("message", "")
    session = request.app.state.session
    llm_router = request.app.state.llm_router
    ws = session.get_workspace(workspace_id)
    if not ws:
        return JSONResponse({"error": "Workspace not found"}, status_code=404)

    session.add_workspace_message(workspace_id, "user", message)

    async def event_generator():
        history = session.get_workspace_history(workspace_id)[:-1]
        sources = [{"doc_id": d, "title": d} for d in ws["document_ids"]]
        full_response = []
        try:
            async for chunk in llm_router.stream(message, history, sources=sources):
                full_response.append(chunk)
                yield {"data": json.dumps({"type": "text", "content": chunk, "sources": sources}, ensure_ascii=False)}
        except Exception as e:
            logger.error("Workspace query failed: %s", e)
            yield {"data": json.dumps({"type": "text", "content": f"오류: {str(e)}"})}

        session.add_workspace_message(workspace_id, "assistant", "".join(full_response))
        yield {"data": json.dumps({"type": "done"})}

    return EventSourceResponse(event_generator())
```

- [ ] **Step 5: Implement dashboard API (mock data for MVP)**

```python
# api/dashboard.py
"""Dashboard API endpoint."""

import logging
from datetime import datetime
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/dashboard/stats")
async def dashboard_stats(request: Request):
    """Return dashboard statistics. Tries ES for real data, falls back to mock."""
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

        # Type distribution
        agg_resp = es.search(index=doc_index, body={
            "size": 0,
            "aggs": {"types": {"terms": {"field": "doc_type.keyword", "size": 20}}}
        })
        type_dist = {b["key"]: b["doc_count"] for b in agg_resp["aggregations"]["types"]["buckets"]}

        return JSONResponse({
            "total_docs": total,
            "classified": classified,
            "unclassified": total - classified,
            "ai_usage": {"daily_count": 0, "daily_limit": 10000},
            "type_distribution": type_dist,
            "recent_activities": [],
            "alerts": [],
        })
    except Exception as e:
        logger.info("ES not available, returning mock dashboard: %s", e)
        return JSONResponse(_mock_stats())


def _mock_stats():
    return {
        "total_docs": 24847,
        "classified": 24512,
        "unclassified": 335,
        "ai_usage": {"daily_count": 3241, "daily_limit": 10000},
        "type_distribution": {
            "계약서": 4200, "시방서": 3800, "보고서": 3100,
            "설계도면": 2800, "품질시험성적서": 2400, "안전관리계획서": 2100,
            "공사일보": 1900, "감리보고서": 1500, "기타": 2747,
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
```

- [ ] **Step 6: Implement graph API**

```python
# api/graph_api.py
"""Graph API endpoint."""

import logging
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/api/graph/{doc_id}")
async def get_graph(doc_id: str, request: Request):
    """Return document relationship graph. Tries Neo4j, falls back to mock."""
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
```

- [ ] **Step 7: Write graph API test**

```python
# tests/test_graph_api.py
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
```

- [ ] **Step 8: Run all tests**

Run: `python -m pytest tests/test_workspace_api.py tests/test_dashboard_api.py tests/test_graph_api.py -v`
Expected: 7 passed

- [ ] **Step 9: Commit**

```bash
git add api/workspace.py api/dashboard.py api/graph_api.py tests/test_workspace_api.py tests/test_dashboard_api.py tests/test_graph_api.py
git commit -m "feat: add workspace, dashboard, and graph API endpoints"
```

### Task 7: Wire up main.py with all new routers

**Files:**
- Modify: `api/main.py`

- [ ] **Step 1: Update main.py to include all routers and CORS**

Add to existing `api/main.py`:

```python
# Add imports at top:
from fastapi.middleware.cors import CORSMiddleware
from api.chat import router as chat_router
from api.workspace import router as workspace_router
from api.dashboard import router as dashboard_router
from api.graph_api import router as graph_router
from api.session import SessionStore
from llm.router import LLMRouter
import yaml

# After app = FastAPI():
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load config and init services
with open("config/settings.yaml", "r", encoding="utf-8") as f:
    _config = yaml.safe_load(f)

app.state.session = SessionStore()
app.state.llm_router = LLMRouter(
    strategy=_config.get("llm_router", {}).get("strategy", "ollama_first"),
    config=_config,
)

# Include routers
app.include_router(chat_router)
app.include_router(workspace_router)
app.include_router(dashboard_router)
app.include_router(graph_router)
```

- [ ] **Step 2: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests pass (existing 53 + new ~23)

- [ ] **Step 3: Commit**

```bash
git add api/main.py
git commit -m "feat: wire up chat, workspace, dashboard, graph routers with CORS"
```

---

## Chunk 3: Frontend — Vue 3 Scaffold + Chat Mode

### Task 8: Vue 3 project scaffold

**Files:**
- Create: `frontend/package.json`, `frontend/vite.config.js`, `frontend/index.html`, `frontend/src/main.js`, `frontend/src/App.vue`, `frontend/src/assets/styles.css`

- [ ] **Step 1: Initialize Vue 3 project**

```bash
cd D:/claude/doc-search
mkdir -p frontend/src/assets frontend/src/router frontend/src/stores frontend/src/api
mkdir -p frontend/src/components/layout frontend/src/components/chat
mkdir -p frontend/src/components/workspace frontend/src/components/dashboard
mkdir -p frontend/src/components/graph frontend/src/components/common
mkdir -p frontend/public
```

- [ ] **Step 2: Create package.json**

```json
{
  "name": "docuai-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "vue": "^3.4.0",
    "vue-router": "^4.3.0",
    "pinia": "^2.1.0",
    "axios": "^1.7.0",
    "d3": "^7.9.0",
    "chart.js": "^4.4.0",
    "vue-chartjs": "^5.3.0",
    "marked": "^12.0.0",
    "highlight.js": "^11.9.0",
    "lucide-vue-next": "^0.370.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "vite": "^5.4.0"
  }
}
```

- [ ] **Step 3: Create vite.config.js with API proxy**

```javascript
// frontend/vite.config.js
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: Create index.html with Noto Sans KR**

```html
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>DocuAI</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700&display=swap" rel="stylesheet">
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.js"></script>
</body>
</html>
```

- [ ] **Step 5: Create styles.css**

```css
/* frontend/src/assets/styles.css */
:root {
  --bg-primary: #ffffff;
  --bg-secondary: #f9fafb;
  --bg-tertiary: #f3f4f6;
  --border: #e5e7eb;
  --text-primary: #111827;
  --text-secondary: #374151;
  --text-muted: #6b7280;
  --text-placeholder: #9ca3af;
  --accent: #3b82f6;
  --accent-light: #eff6ff;
  --accent-border: #bfdbfe;
  --success: #16a34a;
  --warning: #f59e0b;
  --danger: #dc2626;
  --sidebar-width: 260px;
  --panel-width: 400px;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 12px;
  --font-family: 'Noto Sans KR', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: var(--font-family); color: var(--text-primary); background: var(--bg-primary); }
```

- [ ] **Step 6: Create api/client.js**

```javascript
// frontend/src/api/client.js
import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 10000 })

export default {
  // Chat
  getConversations: () => api.get('/conversations').then(r => r.data),
  getMessages: (id) => api.get(`/conversations/${id}/messages`).then(r => r.data),
  deleteConversation: (id) => api.delete(`/conversations/${id}`).then(r => r.data),

  // Workspace
  getWorkspaces: () => api.get('/workspaces').then(r => r.data),
  createWorkspace: (data) => api.post('/workspace', data).then(r => r.data),
  patchWorkspace: (id, data) => api.patch(`/workspace/${id}`, data).then(r => r.data),
  deleteWorkspace: (id) => api.delete(`/workspace/${id}`).then(r => r.data),

  // Dashboard
  getDashboardStats: () => api.get('/dashboard/stats').then(r => r.data),

  // Graph
  getGraph: (docId) => api.get(`/graph/${docId}`).then(r => r.data),

  // SSE streaming for chat
  streamChat(message, conversationId, onEvent) {
    return fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, conversation_id: conversationId }),
    }).then(async (response) => {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              onEvent(data)
            } catch (e) { /* skip malformed */ }
          }
        }
      }
    })
  },

  // SSE streaming for workspace query
  streamWorkspaceQuery(workspaceId, message, onEvent) {
    return fetch(`/api/workspace/${workspaceId}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message }),
    }).then(async (response) => {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop()
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              onEvent(data)
            } catch (e) { /* skip malformed */ }
          }
        }
      }
    })
  },
}
```

- [ ] **Step 7: Create router/index.js**

```javascript
// frontend/src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/chat' },
  { path: '/chat', name: 'chat', component: () => import('../components/chat/ChatView.vue') },
  { path: '/chat/:id', name: 'chat-conversation', component: () => import('../components/chat/ChatView.vue') },
  { path: '/workspace/:id', name: 'workspace', component: () => import('../components/workspace/WorkspaceView.vue') },
  { path: '/dashboard', name: 'dashboard', component: () => import('../components/dashboard/DashboardView.vue') },
]

export default createRouter({ history: createWebHistory(), routes })
```

- [ ] **Step 8: Create main.js**

```javascript
// frontend/src/main.js
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './assets/styles.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
```

- [ ] **Step 9: Create App.vue**

```vue
<!-- frontend/src/App.vue -->
<template>
  <div class="app-layout">
    <AppSidebar />
    <main class="main-content">
      <router-view />
    </main>
    <DetailPanel v-if="ui.panelOpen" />
  </div>
</template>

<script setup>
import AppSidebar from './components/layout/AppSidebar.vue'
import DetailPanel from './components/layout/DetailPanel.vue'
import { useUiStore } from './stores/ui'

const ui = useUiStore()
</script>

<style scoped>
.app-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
</style>
```

- [ ] **Step 10: Update .gitignore for frontend**

Add to existing `.gitignore`:
```
frontend/node_modules/
frontend/dist/
```

- [ ] **Step 11: Install dependencies and verify dev server starts**

```bash
cd frontend && npm install && npm run dev
```

- [ ] **Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold Vue 3 project with Vite, Pinia, Router"
```

### Task 9: Layout components (Sidebar + DetailPanel + ModeTab)

**Files:**
- Create: `frontend/src/components/layout/AppSidebar.vue`, `DetailPanel.vue`, `ModeTab.vue`
- Create: `frontend/src/stores/ui.js`

- [ ] **Step 1: Implement ui.js store**

```javascript
// frontend/src/stores/ui.js
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useUiStore = defineStore('ui', () => {
  const panelOpen = ref(false)
  const panelContent = ref(null) // { type: 'graph' | 'doc-detail', docId: string }
  const currentMode = ref('chat') // 'chat' | 'workspace' | 'dashboard'

  function openPanel(content) { panelContent.value = content; panelOpen.value = true }
  function closePanel() { panelOpen.value = false; panelContent.value = null }
  function setMode(mode) { currentMode.value = mode }

  return { panelOpen, panelContent, currentMode, openPanel, closePanel, setMode }
})
```

- [ ] **Step 2: Implement ModeTab.vue**

```vue
<!-- frontend/src/components/layout/ModeTab.vue -->
<template>
  <div class="mode-tabs">
    <button v-for="tab in tabs" :key="tab.key" :class="{ active: ui.currentMode === tab.key }"
      @click="switchMode(tab.key)">
      {{ tab.icon }} {{ tab.label }}
    </button>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useUiStore } from '../../stores/ui'

const router = useRouter()
const ui = useUiStore()
const tabs = [
  { key: 'chat', icon: '💬', label: '대화' },
  { key: 'workspace', icon: '📁', label: '워크스페이스' },
  { key: 'dashboard', icon: '📊', label: '대시보드' },
]

function switchMode(mode) {
  ui.setMode(mode)
  if (mode === 'chat') router.push('/chat')
  else if (mode === 'dashboard') router.push('/dashboard')
  // workspace requires an ID, handled via workspace list
}
</script>

<style scoped>
.mode-tabs { display: flex; gap: 2px; }
.mode-tabs button {
  flex: 1; padding: 8px 4px; border: none; background: none; border-radius: var(--radius-sm);
  font-size: 10px; color: var(--text-muted); cursor: pointer; font-family: var(--font-family);
}
.mode-tabs button.active { background: var(--accent-light); color: var(--accent); font-weight: 600; }
</style>
```

- [ ] **Step 3: Implement AppSidebar.vue**

```vue
<!-- frontend/src/components/layout/AppSidebar.vue -->
<template>
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="logo"><div class="logo-icon">D</div><span>DocuAI</span></div>
      <button class="new-chat-btn" @click="chatStore.newChat(); $router.push('/chat')">+ 새 대화</button>
    </div>
    <div class="conversation-list">
      <div v-for="conv in chatStore.conversations" :key="conv.id"
        :class="['conv-item', { active: chatStore.currentId === conv.id }]"
        @click="chatStore.loadMessages(conv.id); $router.push(`/chat/${conv.id}`)">
        {{ conv.title }}
      </div>
    </div>
    <div class="sidebar-footer">
      <ModeTab />
    </div>
  </aside>
</template>

<script setup>
import { onMounted } from 'vue'
import { useChatStore } from '../../stores/chat'
import ModeTab from './ModeTab.vue'

const chatStore = useChatStore()
onMounted(() => chatStore.fetchConversations())
</script>

<style scoped>
.sidebar {
  width: var(--sidebar-width); background: var(--bg-primary); border-right: 1px solid var(--border);
  display: flex; flex-direction: column; flex-shrink: 0;
}
.sidebar-header { padding: 16px; border-bottom: 1px solid var(--border); }
.logo { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
.logo-icon {
  width: 28px; height: 28px; background: var(--accent); border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center; color: white; font-weight: 700; font-size: 12px;
}
.logo span { font-weight: 700; font-size: 14px; }
.new-chat-btn {
  width: 100%; padding: 8px; background: var(--bg-tertiary); border: none; border-radius: var(--radius-md);
  cursor: pointer; font-family: var(--font-family); color: var(--text-muted);
}
.conversation-list { flex: 1; overflow-y: auto; padding: 8px; }
.conv-item {
  padding: 8px; border-radius: var(--radius-sm); cursor: pointer; font-size: 12px;
  color: var(--text-secondary); margin-bottom: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.conv-item:hover { background: var(--bg-secondary); }
.conv-item.active { background: var(--accent-light); color: var(--accent); }
.sidebar-footer { border-top: 1px solid var(--border); padding: 8px; }
</style>
```

- [ ] **Step 4: Implement DetailPanel.vue**

```vue
<!-- frontend/src/components/layout/DetailPanel.vue -->
<template>
  <aside class="detail-panel">
    <div class="panel-header">
      <span class="panel-title">{{ title }}</span>
      <div class="panel-actions">
        <button @click="ui.closePanel()">✕</button>
      </div>
    </div>
    <div class="panel-body">
      <GraphView v-if="ui.panelContent?.type === 'graph'" :doc-id="ui.panelContent.docId" />
      <div v-else-if="ui.panelContent?.type === 'doc-detail'" class="doc-detail">
        <p>문서 상세: {{ ui.panelContent.docId }}</p>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useUiStore } from '../../stores/ui'
import GraphView from '../graph/GraphView.vue'

const ui = useUiStore()
const title = computed(() => {
  if (ui.panelContent?.type === 'graph') return '🔗 문서 관계 그래프'
  if (ui.panelContent?.type === 'doc-detail') return '📄 문서 상세'
  return ''
})
</script>

<style scoped>
.detail-panel {
  width: var(--panel-width); background: var(--bg-primary); border-left: 1px solid var(--border);
  display: flex; flex-direction: column; flex-shrink: 0;
}
.panel-header {
  padding: 10px 16px; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between;
}
.panel-title { font-size: 12px; font-weight: 600; }
.panel-actions button {
  background: var(--bg-tertiary); border: none; border-radius: var(--radius-sm);
  padding: 2px 6px; cursor: pointer; font-size: 9px; color: var(--text-muted);
}
.panel-body { flex: 1; overflow: auto; }
</style>
```

- [ ] **Step 5: App.vue already created in Task 8 Step 9 — verify layout renders**

- [ ] **Step 6: Verify layout renders in browser**

Run: `npm run dev`, open http://localhost:3000

- [ ] **Step 7: Commit**

```bash
git add frontend/src/
git commit -m "feat: add layout components - sidebar, detail panel, mode tabs"
```

### Task 10: Chat mode components

**Files:**
- Create: `ChatView.vue`, `MessageList.vue`, `MessageBubble.vue`, `SearchResultCard.vue`, `ChatInput.vue`
- Create: `frontend/src/stores/chat.js`
- Create: `frontend/src/components/common/MarkdownRenderer.vue`, `DocTypeBadge.vue`

- [ ] **Step 1: Implement chat.js Pinia store**

```javascript
// frontend/src/stores/chat.js
import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export const useChatStore = defineStore('chat', () => {
  const conversations = ref([])
  const currentId = ref(null)
  const messages = ref([])
  const isStreaming = ref(false)

  async function fetchConversations() {
    conversations.value = await api.getConversations()
  }

  async function loadMessages(conversationId) {
    currentId.value = conversationId
    messages.value = await api.getMessages(conversationId)
  }

  async function sendMessage(text) {
    // Add user message immediately
    messages.value.push({ role: 'user', content: text, created_at: new Date().toISOString() })
    // Add placeholder for assistant
    const assistantMsg = { role: 'assistant', content: '', search_results: null, related_docs: null, created_at: new Date().toISOString() }
    messages.value.push(assistantMsg)
    isStreaming.value = true

    try {
      await api.streamChat(text, currentId.value, (event) => {
        if (event.type === 'conversation_id') {
          currentId.value = event.id
        } else if (event.type === 'text') {
          assistantMsg.content += event.content
        } else if (event.type === 'search_results') {
          assistantMsg.search_results = event.results
        } else if (event.type === 'related_docs') {
          assistantMsg.related_docs = event.docs
        } else if (event.type === 'done') {
          isStreaming.value = false
        }
      })
    } catch (e) {
      assistantMsg.content += '\n\n⚠️ 연결 오류가 발생했습니다.'
      isStreaming.value = false
    }
    fetchConversations()
  }

  async function deleteConversation(id) {
    await api.deleteConversation(id)
    if (currentId.value === id) { currentId.value = null; messages.value = [] }
    await fetchConversations()
  }

  function newChat() {
    currentId.value = null
    messages.value = []
  }

  return { conversations, currentId, messages, isStreaming, fetchConversations, loadMessages, sendMessage, deleteConversation, newChat }
})
```

- [ ] **Step 2: Implement common components**

MarkdownRenderer.vue (marked + highlight.js), DocTypeBadge.vue (colored badge by doc type).

- [ ] **Step 3: Implement ChatInput.vue**

Text input with Enter-to-send, send button. Emits `send` event.

- [ ] **Step 4: Implement MessageBubble.vue**

User bubble (right, blue) vs assistant bubble (left, gray). Renders markdown for assistant. Includes SearchResultCard if message has search_results.

- [ ] **Step 5: Implement SearchResultCard.vue**

Card with DocTypeBadge, confidence %, snippet, action buttons (열기, 관련문서, 워크스페이스에 추가).

- [ ] **Step 6: Implement MessageList.vue**

Scrollable list of MessageBubble. Auto-scroll to bottom on new message.

- [ ] **Step 7: Implement ChatView.vue**

Composes MessageList + ChatInput. Handles send → store.sendMessage.

- [ ] **Step 8: Wire up router for /chat**

- [ ] **Step 9: Test end-to-end: type message → see SSE response stream**

Start backend: `uvicorn api.main:app --port 8000`
Start frontend: `cd frontend && npm run dev`
Open http://localhost:3000, type a message, verify streaming works.

- [ ] **Step 10: Commit**

```bash
git add frontend/src/
git commit -m "feat: add chat mode with SSE streaming, search result cards"
```

---

## Chunk 4: Frontend — Workspace + Dashboard + Graph

### Task 11: Workspace mode components

**Files:**
- Create: `WorkspaceView.vue`, `SourceDocList.vue`, `QuickActions.vue`, `ContextBanner.vue`
- Create: `frontend/src/stores/workspace.js`

- [ ] **Step 1: Implement workspace.js Pinia store**

State: workspaces[], currentWorkspaceId, documents[], messages[]. Actions: createWorkspace, addDocument, removeDocument, queryWorkspace (SSE).

- [ ] **Step 2: Implement ContextBanner.vue**

Yellow banner: "워크스페이스 모드 — N개 문서 맥락에서 대화 중" + "일반 대화로 전환" link.

- [ ] **Step 3: Implement SourceDocList.vue**

Source document list in sidebar with remove button, "+" add button.

- [ ] **Step 4: Implement QuickActions.vue**

Preset buttons: 요약, 비교, 체크리스트, 이상치, 표 추출. Each sends a preset prompt.

- [ ] **Step 5: Implement WorkspaceView.vue**

Composes ContextBanner + reuses MessageList/ChatInput + SourceDocList in sidebar.

- [ ] **Step 6: Wire up router for /workspace/:id**

- [ ] **Step 7: Test: create workspace → add docs → query**

- [ ] **Step 8: Commit**

```bash
git add frontend/src/
git commit -m "feat: add workspace mode with source docs, quick actions, context queries"
```

### Task 12: Dashboard mode components

**Files:**
- Create: `DashboardView.vue`, `KpiCards.vue`, `TypeChart.vue`, `ActivityFeed.vue`, `AlertCards.vue`
- Create: `frontend/src/stores/dashboard.js`

- [ ] **Step 1: Implement dashboard.js Pinia store**

State: stats (from /api/dashboard/stats). Actions: fetchStats.

- [ ] **Step 2: Implement KpiCards.vue**

4 cards: 전체 문서, 분류완료, 미분류, AI 사용량. Shows number + delta.

- [ ] **Step 3: Implement TypeChart.vue**

Bar chart using vue-chartjs showing document type distribution.

- [ ] **Step 4: Implement ActivityFeed.vue**

Recent activity list with colored dots and timestamps.

- [ ] **Step 5: Implement AlertCards.vue**

3-column alert cards with severity colors (danger/warning/info).

- [ ] **Step 6: Implement DashboardView.vue**

Composes all dashboard sub-components. Fetches stats on mount.

- [ ] **Step 7: Wire up router for /dashboard**

- [ ] **Step 8: Test: navigate to dashboard → verify charts and data**

- [ ] **Step 9: Commit**

```bash
git add frontend/src/
git commit -m "feat: add dashboard with KPI cards, type chart, activity feed, alerts"
```

### Task 13: Graph visualization

**Files:**
- Create: `GraphView.vue`, `GraphLegend.vue`

- [ ] **Step 1: Implement GraphLegend.vue**

Color-coded legend for document types.

- [ ] **Step 2: Implement GraphView.vue**

D3.js force-directed graph. Props: `docId`. On mount: fetch `/api/graph/{docId}`, render nodes + edges. Features:
- Nodes colored by doc_type
- Central node (selected) is larger
- Edges with opacity based on similarity
- Zoom/pan with d3-zoom
- Node click → emit `select-node` event
- Tooltip on hover with doc name + type

- [ ] **Step 3: Integrate into DetailPanel**

When user clicks "관계 그래프 보기" on a search result, open DetailPanel with GraphView.

- [ ] **Step 4: Test: search → click graph → see visualization**

- [ ] **Step 5: Commit**

```bash
git add frontend/src/
git commit -m "feat: add D3.js document relationship graph visualization"
```

---

## Chunk 5: Integration + Polish

### Task 14: Build production bundle + FastAPI static serving

**Files:**
- Modify: `api/main.py`
- Modify: `frontend/vite.config.js`

- [ ] **Step 1: Configure Vite build output to `frontend/dist`**

- [ ] **Step 2: Add StaticFiles mount to FastAPI**

```python
# In api/main.py, after all routers:
import os
from fastapi.staticfiles import StaticFiles

dist_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(dist_path):
    app.mount("/", StaticFiles(directory=dist_path, html=True), name="static")
```

- [ ] **Step 3: Build frontend and test**

```bash
cd frontend && npm run build
cd .. && uvicorn api.main:app --port 8000
# Open http://localhost:8000 — should serve Vue app
```

- [ ] **Step 4: Commit**

```bash
git add api/main.py frontend/vite.config.js
git commit -m "feat: serve Vue production build via FastAPI static files"
```

### Task 15: Run full test suite + push

- [ ] **Step 1: Run all Python tests**

```bash
python -m pytest tests/ -v
```
Expected: All pass (53 existing + ~23 new = ~76)

- [ ] **Step 2: Build frontend**

```bash
cd frontend && npm run build
```

- [ ] **Step 3: Final commit and push**

```bash
git add frontend/src/ frontend/public/ frontend/package.json frontend/vite.config.js frontend/index.html
git add api/ llm/ tests/ config/ docs/ .gitignore
git status  # verify no unwanted files
git commit -m "feat: DocuAI frontend MVP - chat, workspace, dashboard, graph"
git push origin main
```
