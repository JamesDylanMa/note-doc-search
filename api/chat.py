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

    is_new = False
    if not conversation_id:
        conv = session.create_conversation()
        conversation_id = conv["id"]
        is_new = True

    session.add_message(conversation_id, "user", message)

    async def event_generator():
        if is_new:
            yield {"data": json.dumps({"type": "conversation_id", "id": conversation_id})}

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

        history = session.get_history(conversation_id)[:-1]
        full_response = []
        try:
            async for chunk in llm_router.stream(message, history, search_results=search_results):
                full_response.append(chunk)
                yield {"data": json.dumps({"type": "text", "content": chunk}, ensure_ascii=False)}
        except Exception as e:
            logger.error("LLM streaming failed: %s", e)
            yield {"data": json.dumps({"type": "text", "content": f"죄송합니다. AI 응답 생성 중 오류가 발생했습니다: {str(e)}"})}

        session.add_message(conversation_id, "assistant", "".join(full_response),
                           search_results=search_results or None)
        yield {"data": json.dumps({"type": "done"})}

    return EventSourceResponse(event_generator())
