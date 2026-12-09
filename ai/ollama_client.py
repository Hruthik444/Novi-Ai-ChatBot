"""Ollama local API client with non-blocking QThread worker for streaming responses."""

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Generator, List, Optional, Tuple
from PySide6.QtCore import QThread, Signal


class OllamaClient:
    """Client for local Ollama HTTP API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5-coder:7b",
        temperature: float = 0.7,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def check_connection(self) -> Tuple[bool, str, List[str]]:
        """Check if Ollama is accessible and list installed models."""
        url = f"{self.base_url}/api/tags"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8"))
                    models = [m.get("name") for m in data.get("models", []) if m.get("name")]
                    return True, "Ollama connected", models
                return False, f"Unexpected HTTP status {resp.status}", []
        except urllib.error.URLError as e:
            return False, f"Cannot connect to Ollama at {self.base_url}: {e.reason}", []
        except Exception as e:
            return False, f"Ollama connection error: {e}", []

    def list_models(self) -> List[str]:
        """Return list of installed model names."""
        is_ok, _, models = self.check_connection()
        return models if is_ok else []

    def resolve_model(self, requested_model: Optional[str] = None) -> str:
        """Resolve model name, falling back to an installed model if needed."""
        target = requested_model or self.model
        available = self.list_models()

        if not available:
            # If Ollama is offline or has no models yet, return target
            return target

        # Exact match or match without tag
        for m in available:
            if m == target or m.split(":")[0] == target.split(":")[0]:
                return m

        # Fallback to the first available model
        return available[0]

    def chat_stream(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
    ) -> Generator[str, None, None]:
        """Stream tokens from Ollama /api/chat endpoint."""
        active_model = self.resolve_model(model)
        url = f"{self.base_url}/api/chat"

        payload = {
            "model": active_model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": self.temperature,
            },
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                for raw_line in resp:
                    if not raw_line:
                        continue
                    line_str = raw_line.decode("utf-8").strip()
                    if not line_str:
                        continue

                    try:
                        chunk = json.loads(line_str)
                    except json.JSONDecodeError:
                        continue

                    if "error" in chunk:
                        raise RuntimeError(f"Ollama error: {chunk['error']}")

                    msg = chunk.get("message", {})
                    token = msg.get("content", "")
                    if token:
                        yield token

                    if chunk.get("done", False):
                        break

        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Ollama HTTP {e.code}: {e.reason} ({err_body})")
        except urllib.error.URLError as e:
            raise ConnectionError(
                f"Cannot connect to Ollama server at {self.base_url}. "
                f"Make sure Ollama is running (ollama serve). Error: {e.reason}"
            )
        except TimeoutError:
            raise TimeoutError(f"Ollama request timed out after {self.timeout}s.")


class OllamaWorkerThread(QThread):
    """Background worker thread to handle Ollama chat requests non-blockingly."""

    token_received = Signal(str)
    finished = Signal(str)
    error = Signal(str)

    def __init__(
        self,
        client: OllamaClient,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        parent: Optional[Any] = None,
    ) -> None:
        super().__init__(parent)
        self.client = client
        self.messages = messages
        self.model = model
        self._is_cancelled = False

    def cancel(self) -> None:
        """Request cancellation of streaming request."""
        self._is_cancelled = True

    def run(self) -> None:
        """Worker thread entry point."""
        accumulated_text = ""
        try:
            for token in self.client.chat_stream(self.messages, model=self.model):
                if self._is_cancelled:
                    break
                accumulated_text += token
                self.token_received.emit(token)

            if not self._is_cancelled:
                self.finished.emit(accumulated_text)

        except Exception as e:
            if not self._is_cancelled:
                self.error.emit(str(e))
