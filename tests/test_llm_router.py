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
