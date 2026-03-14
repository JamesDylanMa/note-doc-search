import pytest
from unittest.mock import patch, MagicMock
from llm.ollama_client import OllamaClient


def test_build_request_body():
    client = OllamaClient(base_url="http://localhost:11434", model="llama3")
    body = client._build_request_body("Hello", [{"role": "user", "content": "Hi"}])
    assert body["model"] == "llama3"
    assert body["stream"] is True
    assert len(body["messages"]) == 2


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
