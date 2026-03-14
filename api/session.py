"""In-memory session store for conversations and workspaces."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional


class SessionStore:
    def __init__(self):
        self._conversations: Dict[str, dict] = {}
        self._workspaces: Dict[str, dict] = {}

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
        if role == "user" and len(conv["messages"]) == 1:
            conv["title"] = content[:30] + ("..." if len(content) > 30 else "")
        return msg

    def delete_conversation(self, conversation_id: str):
        self._conversations.pop(conversation_id, None)

    def get_history(self, conversation_id: str) -> List[Dict[str, str]]:
        msgs = self.get_messages(conversation_id)
        return [{"role": m["role"], "content": m["content"]} for m in msgs]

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
