"""
agent.py – Core agent loop: sends messages to Ollama, handles streaming,
parses tool calls, executes them, and feeds results back.
"""

import json
import re
import requests
from typing import Generator, List, Dict, Any, Optional

from tools import ToolExecutor, get_tool_system_prompt

TOOL_CALL_RE = re.compile(r"<<<TOOL>>>(.*?)<<<END>>>", re.DOTALL)

OLLAMA_DEFAULT_URL = "http://localhost:11434"


class OllamaAgent:
    def __init__(
        self,
        model: str,
        working_dir: str,
        base_url: str = OLLAMA_DEFAULT_URL,
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.executor = ToolExecutor(working_dir)
        self.history: List[Dict[str, str]] = []
        self.system_prompt = get_tool_system_prompt()

    # ── Ollama helpers ─────────────────────────────────────────────────────────

    def list_models(self) -> List[str]:
        """Return list of installed Ollama model names."""
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=5)
            r.raise_for_status()
            data = r.json()
            return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []

    def health_check(self) -> bool:
        """Returns True if Ollama is reachable."""
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def _stream_chat(self, messages: List[Dict]) -> Generator[str, None, None]:
        """Stream tokens from Ollama /api/chat."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }
        with requests.post(
            f"{self.base_url}/api/chat",
            json=payload,
            stream=True,
            timeout=120,
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                    content = chunk.get("message", {}).get("content", "")
                    if content:
                        yield content
                    if chunk.get("done"):
                        break
                except json.JSONDecodeError:
                    continue

    # ── Public API ─────────────────────────────────────────────────────────────

    def chat(
        self,
        user_message: str,
        on_token=None,
        on_tool_call=None,
        on_tool_result=None,
    ) -> str:
        """
        Send a user message, get streaming response, execute tool calls,
        and return the final full response text.

        Callbacks:
          on_token(token: str)              – called for each streamed token
          on_tool_call(name, params)        – called when a tool is invoked
          on_tool_result(name, result)      – called after tool returns
        """
        self.history.append({"role": "user", "content": user_message})

        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.history,
        ]

        # Agentic loop: keep going while there are pending tool calls
        max_iterations = 10
        for _ in range(max_iterations):
            full_response = ""

            for token in self._stream_chat(messages):
                full_response += token
                if on_token:
                    on_token(token)

            # Check for tool calls in the response
            tool_calls = TOOL_CALL_RE.findall(full_response)

            if not tool_calls:
                # No tool calls → done
                self.history.append({"role": "assistant", "content": full_response})
                return full_response

            # Process each tool call
            tool_results_text = ""
            for raw in tool_calls:
                try:
                    call = json.loads(raw.strip())
                    tool_name = call.get("tool", "")
                    params = call.get("params", {})
                except json.JSONDecodeError as e:
                    tool_results_text += f"\n[Tool parse error: {e}]\n"
                    continue

                if on_tool_call:
                    on_tool_call(tool_name, params)

                result = self.executor.execute(tool_name, params)

                if on_tool_result:
                    on_tool_result(tool_name, result)

                tool_results_text += f"\n[Tool result for {tool_name}]:\n{result}\n"

            # Add assistant message + tool results, then loop
            messages.append({"role": "assistant", "content": full_response})
            messages.append({"role": "user", "content": f"Tool results:{tool_results_text}\nContinue your response."})
            self.history.append({"role": "assistant", "content": full_response})
            self.history.append({"role": "user", "content": f"Tool results:{tool_results_text}"})

        return full_response

    def clear_history(self):
        self.history = []

    def set_model(self, model: str):
        self.model = model
