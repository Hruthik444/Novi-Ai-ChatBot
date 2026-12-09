"""Safe workspace file search and inspection tool."""

import sys
from pathlib import Path
from typing import List


# Restrict operations to the project root directory
if getattr(sys, "frozen", False):
    WORKSPACE_ROOT = Path(sys.executable).parent
else:
    WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def file_search(pattern: str, max_results: int = 15) -> str:
    """Search for files in the project workspace matching a name or glob pattern."""
    clean_pat = pattern.strip()
    if not clean_pat:
        return "Error: Empty search pattern"

    # Avoid directory traversal attempts
    if ".." in clean_pat or clean_pat.startswith(("/", "\\")):
        return "Error: Invalid pattern path (access restricted to workspace)"

    # Add wildcards if plain word
    glob_pat = clean_pat if ("*" in clean_pat or "?" in clean_pat) else f"*{clean_pat}*"

    try:
        matches: List[Path] = []
        for p in WORKSPACE_ROOT.rglob(glob_pat):
            # Skip hidden or pycache directories
            if any(part.startswith(".") or part == "__pycache__" for part in p.parts):
                continue
            matches.append(p)
            if len(matches) >= max_results:
                break

        if not matches:
            return f"No files found matching pattern '{pattern}'."

        results = [f"- {p.relative_to(WORKSPACE_ROOT).as_posix()}" for p in matches]
        return f"Found {len(results)} matching files:\n" + "\n".join(results)
    except Exception as e:
        return f"Error searching files: {e}"


def read_file_preview(file_path: str, max_lines: int = 40) -> str:
    """Read a safe preview of a text file inside the workspace."""
    target = (WORKSPACE_ROOT / file_path).resolve()

    # Security check: must reside inside WORKSPACE_ROOT
    if not str(target).startswith(str(WORKSPACE_ROOT.resolve())):
        return "Error: Access denied (file must be within project workspace)"

    if not target.exists() or not target.is_file():
        return f"Error: File '{file_path}' does not exist or is not a regular file."

    # Prevent reading very large files or binary files
    if target.stat().st_size > 1_000_000:
        return f"Error: File '{file_path}' is too large to preview (>1MB)."

    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            lines = [f.readline() for _ in range(max_lines)]
        preview = "".join(lines)
        return f"--- Preview of {file_path} (first {len(lines)} lines) ---\n{preview}"
    except Exception as e:
        return f"Error reading file '{file_path}': {e}"
