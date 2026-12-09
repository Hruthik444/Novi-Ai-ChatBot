"""Agent coordinator that detects tool calls, verifies confirmation, and coordinates execution."""

from typing import Any, Callable, Dict, Optional, Tuple
from PySide6.QtCore import QObject, Signal

from ai.ollama_client import OllamaClient
from ai.tool_registry import ToolRegistry


class AgentCoordinator(QObject):
    """Coordinates tool parsing, execution, and confirmation safeguards."""

    tool_started = Signal(str, dict)  # (tool_name, args)
    tool_finished = Signal(str, str)  # (tool_name, result)
    confirmation_required = Signal(str, dict)  # (tool_name, args)

    def __init__(self, tool_registry: Optional[ToolRegistry] = None, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.registry = tool_registry or ToolRegistry()

    def check_for_tool_call(self, text: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """Check if response text contains a tool call request."""
        return self.registry.parse_tool_call(text)

    def execute_call(self, tool_name: str, args: Dict[str, Any]) -> str:
        """Execute a tool call safely."""
        tool = self.registry.get_tool(tool_name)
        if not tool:
            return f"Error: Tool '{tool_name}' is not recognized."

        if tool.requires_confirmation:
            self.confirmation_required.emit(tool_name, args)
            return f"Action requires user confirmation: {tool_name} with args {args}"

        self.tool_started.emit(tool_name, args)
        result = self.registry.execute_tool(tool_name, args)
        self.tool_finished.emit(tool_name, result)
        return result
