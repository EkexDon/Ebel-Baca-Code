"""
tools.py – Tool implementations for the Ollama Code CLI agent.
Each tool is a callable that returns a string result.
"""

import os
import subprocess
import json
from pathlib import Path


# ─── Tool Definitions (sent to the model as context) ──────────────────────────

TOOL_DEFINITIONS = [
    {
        "name": "read_file",
        "description": "Read the contents of a file at the given path.",
        "parameters": {
            "path": "string – absolute or relative path to the file"
        }
    },
    {
        "name": "write_file",
        "description": "Write content to a file. Creates parent directories if needed.",
        "parameters": {
            "path": "string – file path",
            "content": "string – content to write"
        }
    },
    {
        "name": "list_dir",
        "description": "List the contents of a directory as a tree.",
        "parameters": {
            "path": "string – directory path (default: current working directory)"
        }
    },
    {
        "name": "run_command",
        "description": "Run a shell command (PowerShell on Windows) and return the output.",
        "parameters": {
            "command": "string – the command to execute"
        }
    },
    {
        "name": "search_files",
        "description": "Search for a text pattern in files inside a directory.",
        "parameters": {
            "pattern": "string – text to search for",
            "path": "string – directory to search in (default: cwd)",
            "extension": "string – optional file extension filter, e.g. '.py'"
        }
    },
    {
        "name": "semantic_search",
        "description": "Search the codebase using RAG/semantic embeddings to find deeply hidden context.",
        "parameters": {
            "query": "string – natural language question or description of what you are looking for"
        }
    },
]


def get_tool_system_prompt() -> str:
    """Return the system prompt section describing available tools."""
    tool_lines = []
    for t in TOOL_DEFINITIONS:
        params = "\n".join(f"  - {k}: {v}" for k, v in t["parameters"].items())
        tool_lines.append(f"### {t['name']}\n{t['description']}\nParameters:\n{params}")
    tools_text = "\n\n".join(tool_lines)
    return f"""You are Ollama Code, a powerful AI coding assistant running locally.
You can call tools to interact with the file system and run commands.

To call a tool, output a JSON block starting with <<<TOOL>>> and ending with <<<END>>>:
<<<TOOL>>>
{{
  "tool": "tool_name",
  "params": {{
    "param1": "value1"
  }}
}}
<<<END>>>

After calling a tool, you will receive the result and can continue your response.
You may call multiple tools in sequence. Always explain what you are doing.

Available tools:

{tools_text}

Important rules:
- Always prefer reading files before editing them.
- When writing files, show the full content.
- Be concise but thorough in explanations.
- If a command might be destructive, warn the user first.
"""


# ─── Tool Executor ─────────────────────────────────────────────────────────────

class ToolExecutor:
    def __init__(self, working_dir: str):
        self.working_dir = working_dir

    def _resolve(self, path: str) -> str:
        p = Path(path)
        if not p.is_absolute():
            p = Path(self.working_dir) / p
        return str(p)

    def execute(self, tool_name: str, params: dict) -> str:
        """Dispatch a tool call and return the result as a string."""
        try:
            if tool_name == "read_file":
                return self._read_file(params.get("path", ""))
            elif tool_name == "write_file":
                return self._write_file(params.get("path", ""), params.get("content", ""))
            elif tool_name == "list_dir":
                return self._list_dir(params.get("path", self.working_dir))
            elif tool_name == "run_command":
                return self._run_command(params.get("command", ""))
            elif tool_name == "search_files":
                return self._search_files(
                    params.get("pattern", ""),
                    params.get("path", self.working_dir),
                    params.get("extension", "")
                )
            elif tool_name == "semantic_search":
                import rag
                return rag.semantic_search(self.working_dir, params.get("query", ""))
            else:
                return f"Error: Unknown tool '{tool_name}'"
        except Exception as e:
            return f"Error executing {tool_name}: {e}"

    def _read_file(self, path: str) -> str:
        full = self._resolve(path)
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        lines = content.splitlines()
        if len(lines) > 500:
            return "\n".join(lines[:500]) + f"\n\n... (truncated, {len(lines)} total lines)"
        return content

    def _write_file(self, path: str, content: str) -> str:
        full = self._resolve(path)
        os.makedirs(os.path.dirname(full), exist_ok=True) if os.path.dirname(full) else None
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✓ Written {len(content)} characters to {full}"

    def _list_dir(self, path: str) -> str:
        full = self._resolve(path)
        lines = [f"📁 {full}"]
        try:
            entries = sorted(Path(full).iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
        except PermissionError:
            return f"Permission denied: {full}"
        self._build_tree(entries, lines, prefix="", depth=0, max_depth=3)
        return "\n".join(lines)

    def _build_tree(self, entries, lines, prefix, depth, max_depth):
        if depth >= max_depth:
            return
        entries = [e for e in entries if not e.name.startswith(".")]
        for i, entry in enumerate(entries):
            is_last = (i == len(entries) - 1)
            connector = "└── " if is_last else "├── "
            icon = "📁 " if entry.is_dir() else "📄 "
            lines.append(f"{prefix}{connector}{icon}{entry.name}")
            if entry.is_dir():
                extension = "    " if is_last else "│   "
                try:
                    sub = sorted(entry.iterdir(), key=lambda e: (e.is_file(), e.name.lower()))
                    self._build_tree(sub, lines, prefix + extension, depth + 1, max_depth)
                except PermissionError:
                    lines.append(f"{prefix}{extension}  (permission denied)")

    def _run_command(self, command: str) -> str:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            cwd=self.working_dir,
            timeout=30,
            encoding="utf-8",
            errors="replace"
        )
        out = result.stdout.strip()
        err = result.stderr.strip()
        parts = []
        if out:
            parts.append(out)
        if err:
            parts.append(f"[stderr]\n{err}")
        if result.returncode != 0:
            parts.append(f"[exit code: {result.returncode}]")
        return "\n".join(parts) if parts else "(no output)"

    def _search_files(self, pattern: str, path: str, extension: str = "") -> str:
        full = self._resolve(path)
        matches = []
        for root, dirs, files in os.walk(full):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", ".git")]
            for fname in files:
                if extension and not fname.endswith(extension):
                    continue
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        for lineno, line in enumerate(f, 1):
                            if pattern.lower() in line.lower():
                                rel = os.path.relpath(fpath, full)
                                matches.append(f"{rel}:{lineno}: {line.rstrip()}")
                                if len(matches) >= 50:
                                    return "\n".join(matches) + "\n(truncated at 50 matches)"
                except Exception:
                    pass
        if not matches:
            return f"No matches for '{pattern}' in {full}"
        return "\n".join(matches)
