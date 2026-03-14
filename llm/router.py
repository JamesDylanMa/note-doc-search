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
