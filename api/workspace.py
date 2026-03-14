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
