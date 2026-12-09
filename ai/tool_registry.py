"""Tool registry and execution coordinator with safety confirmation safeguards."""

import inspect
import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from tools.calculator import calculate
from tools.file_search import file_search, read_file_preview
from tools.system_info import get_current_time, get_system_info


@dataclass
class Tool:
    """Tool specification and execution handler."""
    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]
    requires_confirmation: bool = False  # If True, user must confirm before executing!


class ToolRegistry:
    """Manages available tools, schema generation, and safe execution."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}
        self._register_default_tools()

    def register(self, tool: Tool) -> None:
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[Tool]:
        return self._tools.get(name)

    def list_tools(self) -> List[Tool]:
        return list(self._tools.values())

    def _register_default_tools(self) -> None:
        """Register safe built-in tools."""
        # 1. Calculator
        self.register(
            Tool(
                name="calculator",
                description="Safely evaluate a mathematical expression (e.g. '25 * 4', 'sqrt(144) + 10', 'sin(pi / 2)').",
                parameters={
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string", "description": "Mathematical expression to evaluate"}
                    },
                    "required": ["expression"],
                },
                func=calculate,
                requires_confirmation=False,
            )
        )

        # 2. File search
        self.register(
            Tool(
                name="file_search",
                description="Search for files in the project workspace by name or pattern.",
                parameters={
                    "type": "object",
                    "properties": {
                        "pattern": {"type": "string", "description": "Glob or keyword pattern to match"}
                    },
                    "required": ["pattern"],
                },
                func=file_search,
                requires_confirmation=False,
            )
        )

        # 3. Read file preview
        self.register(
            Tool(
                name="read_file_preview",
                description="Read a safe preview of a text file inside the project workspace.",
                parameters={
                    "type": "object",
                    "properties": {
                        "file_path": {"type": "string", "description": "Relative path to file in workspace"}
                    },
                    "required": ["file_path"],
                },
                func=read_file_preview,
                requires_confirmation=False,
            )
        )

        # 4. System Info
        self.register(
            Tool(
                name="system_info",
                description="Get current system specifications, OS, Python version, and workspace path.",
                parameters={"type": "object", "properties": {}},
                func=get_system_info,
                requires_confirmation=False,
            )
        )

        # 5. Current Time
        self.register(
            Tool(
                name="get_current_time",
                description="Get current local time and date.",
                parameters={"type": "object", "properties": {}},
                func=get_current_time,
                requires_confirmation=False,
            )
        )

    def generate_tool_prompt_instructions(self) -> str:
        """Generate concise tool call instructions for LLMs."""
        tool_descriptions = []
        for t in self._tools.values():
            tool_descriptions.append(f"- {t.name}: {t.description}")

        tools_text = "\n".join(tool_descriptions)
        return (
            "You have access to the following local tools:\n"
            f"{tools_text}\n\n"
            "To use a tool, output a single line formatted exactly as:\n"
            "[TOOL_CALL: tool_name(arg_name=\"value\", ...)]\n"
            "If no tool is needed, respond naturally."
        )

    def parse_tool_call(self, text: str) -> Optional[Tuple[str, Dict[str, Any]]]:
        """Detect and parse [TOOL_CALL: tool_name(...)] syntax in model response."""
        pattern = r"\[TOOL_CALL:\s*([a-zA-Z0-9_]+)\((.*?)\)\]"
        match = re.search(pattern, text)
        if not match:
            return None

        tool_name = match.group(1).strip()
        args_str = match.group(2).strip()

        args: Dict[str, Any] = {}
        if args_str:
            # Parse key="value" or key='value' or key=123
            arg_pattern = r'([a-zA-Z0-9_]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s,]+))'
            for arg_match in re.finditer(arg_pattern, args_str):
                k = arg_match.group(1)
                v = arg_match.group(2) if arg_match.group(2) is not None else (
                    arg_match.group(3) if arg_match.group(3) is not None else arg_match.group(4)
                )
                args[k] = v

        return tool_name, args

    def execute_tool(self, tool_name: str, args: Dict[str, Any]) -> str:
        """Safely execute a registered tool."""
        tool = self.get_tool(tool_name)
        if not tool:
            return f"Error: Tool '{tool_name}' not found."

        try:
            # Inspect tool function signature to match arguments
            sig = inspect.signature(tool.func)
            filtered_args = {}
            for param_name, param in sig.parameters.items():
                if param_name in args:
                    filtered_args[param_name] = args[param_name]
                elif param.default is inspect.Parameter.empty:
                    # If single positional parameter, use first available arg
                    if len(args) == 1 and len(sig.parameters) == 1:
                        first_val = next(iter(args.values()))
                        filtered_args[param_name] = first_val

            return str(tool.func(**filtered_args))
        except Exception as e:
            return f"Error executing tool '{tool_name}': {e}"
