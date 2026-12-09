"""Unit tests for Phase 9 tools and agent coordinator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai.agent import AgentCoordinator
from ai.tool_registry import Tool, ToolRegistry
from tools.calculator import calculate
from tools.file_search import file_search, read_file_preview
from tools.system_info import get_current_time, get_system_info


def test_calculator_tool():
    assert calculate("12 * 12") == "144"
    assert calculate("sqrt(144) + 10") == "22"
    assert calculate("2 ** 8") == "256"
    assert calculate("10 / 0") == "Error: Division by zero"
    # Safe AST rejects arbitrary code
    assert "Error evaluating" in calculate("__import__('os').system('dir')")


def test_file_search_and_preview():
    # Search for known file
    res = file_search("config.json")
    assert "config.json" in res

    # Path traversal rejected
    trav = file_search("../secret")
    assert "Error: Invalid pattern path" in trav

    # Read preview
    preview = read_file_preview("config.json", max_lines=5)
    assert "ollama_url" in preview

    # Out of workspace rejected
    bad_read = read_file_preview("../../windows/win.ini")
    assert "Error: Access denied" in bad_read


def test_system_info():
    info = get_system_info()
    assert "Operating System" in info
    assert "Python Version" in info

    time_str = get_current_time()
    assert "Current date and time" in time_str


def test_tool_registry_and_parsing():
    registry = ToolRegistry()
    assert registry.get_tool("calculator") is not None

    # Parse tool call
    call = registry.parse_tool_call('Sure! [TOOL_CALL: calculator(expression="50 * 2")]')
    assert call is not None
    tool_name, args = call
    assert tool_name == "calculator"
    assert args.get("expression") == "50 * 2"

    # Execute tool
    exec_res = registry.execute_tool(tool_name, args)
    assert exec_res == "100"


def test_agent_confirmation_safeguard():
    registry = ToolRegistry()
    # Register sensitive tool requiring confirmation
    registry.register(
        Tool(
            name="format_disk",
            description="Dangerous action",
            parameters={},
            func=lambda: "Formatted",
            requires_confirmation=True,
        )
    )

    coordinator = AgentCoordinator(registry)
    confirmations = []
    coordinator.confirmation_required.connect(lambda name, args: confirmations.append(name))

    res = coordinator.execute_call("format_disk", {})
    assert "Action requires user confirmation" in res
    assert len(confirmations) == 1
    assert confirmations[0] == "format_disk"


if __name__ == "__main__":
    test_calculator_tool()
    test_file_search_and_preview()
    test_system_info()
    test_tool_registry_and_parsing()
    test_agent_confirmation_safeguard()
    print("test_tools: ALL PASSED")
