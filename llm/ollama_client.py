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
