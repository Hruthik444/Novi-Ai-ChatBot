"""Tests for OllamaClient, PromptManager, and OllamaWorkerThread."""

import sys
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from ai.ollama_client import OllamaClient, OllamaWorkerThread
from ai.prompt_manager import PromptManager


def test_prompt_manager():
    pm = PromptManager("Custom pet system prompt")
    messages = pm.build_chat_messages(
        user_message="Hello!",
        conversation_history=[
            {"role": "user", "content": "Prev user"},
            {"role": "assistant", "content": "Prev assistant"},
        ],
    )
    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == "Custom pet system prompt"
    assert messages[1]["role"] == "user"
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "user"
    assert messages[3]["content"] == "Hello!"


def test_ollama_client_configuration_and_resolve():
    client = OllamaClient(
        base_url="http://localhost:11434",
        model="test-model",
        temperature=0.5,
    )
    assert client.base_url == "http://localhost:11434"
    assert client.model == "test-model"
    assert client.temperature == 0.5

    # Mock list_models behavior
    client.list_models = lambda: ["qwen2.5-coder:7b", "gemma4:12b"]
    assert client.resolve_model("qwen2.5-coder:7b") == "qwen2.5-coder:7b"
    assert client.resolve_model("non-existent-model") == "qwen2.5-coder:7b"


def test_ollama_client_invalid_connection_handling():
    # Test connection against an inactive port (guaranteed error)
    client = OllamaClient(base_url="http://127.0.0.1:59999", timeout=1.0)
    is_ok, msg, models = client.check_connection()
    assert is_ok is False
    assert "Cannot connect" in msg or "error" in msg.lower()
    assert models == []

    # Test chat_stream raises ConnectionError
    try:
        list(client.chat_stream([{"role": "user", "content": "hi"}]))
        assert False, "Should have raised ConnectionError"
    except ConnectionError as e:
        assert "Cannot connect to Ollama" in str(e)


def test_ollama_worker_thread_mock_stream():
    app = QApplication.instance() or QApplication(sys.argv)

    class MockOllamaClient(OllamaClient):
        def chat_stream(self, messages, model=None):
            yield "Hello"
            yield " "
            yield "World"

    mock_client = MockOllamaClient()
    worker = OllamaWorkerThread(
        client=mock_client,
        messages=[{"role": "user", "content": "Hi"}],
    )

    tokens = []
    finished_response = []

    worker.token_received.connect(tokens.append)
    worker.finished.connect(finished_response.append)

    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    worker.error.connect(loop.quit)

    worker.start()
    loop.exec()

    assert tokens == ["Hello", " ", "World"]
    assert finished_response == ["Hello World"]


def test_ollama_worker_thread_cancellation():
    app = QApplication.instance() or QApplication(sys.argv)

    import time

    class SlowMockClient(OllamaClient):
        def chat_stream(self, messages, model=None):
            for i in range(10):
                time.sleep(0.02)
                yield f"tok{i}"

    slow_client = SlowMockClient()
    worker = OllamaWorkerThread(
        client=slow_client,
        messages=[{"role": "user", "content": "Hi"}],
    )

    tokens = []
    def on_token(t):
        tokens.append(t)
        if len(tokens) == 2:
            worker.cancel()

    worker.token_received.connect(on_token)

    loop = QEventLoop()
    worker.finished.connect(loop.quit)
    worker.error.connect(loop.quit)

    # Safety timeout
    QTimer.singleShot(1000, loop.quit)

    worker.start()
    loop.exec()

    assert len(tokens) <= 3, f"Expected cancellation to stop token streaming early, got {tokens}"


if __name__ == "__main__":
    test_prompt_manager()
    test_ollama_client_configuration_and_resolve()
    test_ollama_client_invalid_connection_handling()
    test_ollama_worker_thread_mock_stream()
    test_ollama_worker_thread_cancellation()
    print("test_ollama_client: ALL PASSED")
