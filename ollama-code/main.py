"""
main.py – Ollama Code CLI entry point.
Run with: python main.py [--model <name>] [--url <url>] [--dir <path>]
"""

import argparse
import os
import sys
import threading

# Fix Windows terminal encoding
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from prompt_toolkit.styles import Style
from prompt_toolkit.formatted_text import HTML

from agent import OllamaAgent, OLLAMA_DEFAULT_URL
import ui

# ─── Prompt style ─────────────────────────────────────────────────────────────

PROMPT_STYLE = Style.from_dict({
    "prompt": "ansicyan bold",
})


def get_prompt_tokens():
    return HTML("<prompt>❯ </prompt>")


# ─── Main CLI loop ─────────────────────────────────────────────────────────────

def run(model: str, base_url: str, working_dir: str):
    agent = OllamaAgent(model=model, working_dir=working_dir, base_url=base_url)

    # ── Startup checks ─────────────────────────────────────────────────────
    ui.console.clear()
    ui.print_header(model, working_dir)

    if not agent.health_check():
        ui.print_error(
            f"Could not connect to Ollama at {base_url}\n"
            "  Make sure Ollama is running: start the Ollama app or run 'ollama serve'"
        )
        sys.exit(1)

    ui.print_success(f"Connected to Ollama at {base_url}")

    # ── Input session ──────────────────────────────────────────────────────
    session = PromptSession(history=InMemoryHistory())

    while True:
        try:
            raw = session.prompt(get_prompt_tokens(), style=PROMPT_STYLE).strip()
        except (KeyboardInterrupt, EOFError):
            ui.print_info("Use /exit to quit.")
            continue

        if not raw:
            continue

        # ── Built-in commands ──────────────────────────────────────────────
        if raw.startswith("/"):
            parts = raw.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if cmd == "/exit":
                ui.print_info("Goodbye! 👋")
                break

            elif cmd == "/help":
                ui.print_help()

            elif cmd == "/models":
                models = agent.list_models()
                ui.print_models(models)

            elif cmd == "/model":
                if not arg:
                    ui.print_error("Usage: /model <model-name>")
                else:
                    agent.set_model(arg)
                    ui.print_success(f"Switched to model: {arg}")
                    ui.print_header(arg, working_dir)

            elif cmd == "/clear":
                agent.clear_history()
                ui.console.clear()
                ui.print_header(agent.model, working_dir)
                ui.print_success("Conversation history cleared.")

            elif cmd == "/dir":
                if not arg:
                    ui.print_info(f"Current working directory: {working_dir}")
                else:
                    new_dir = os.path.abspath(arg)
                    if os.path.isdir(new_dir):
                        working_dir = new_dir
                        agent.executor.working_dir = new_dir
                        ui.print_success(f"Working directory changed to: {new_dir}")
                        ui.print_header(agent.model, working_dir)
                    else:
                        ui.print_error(f"Directory not found: {new_dir}")

            elif cmd == "/index":
                ui.print_info(f"Indexing codebase in {working_dir} for RAG...")
                import rag
                total = rag.index_codebase(working_dir, on_progress=lambda msg: ui.print_streaming_token(f"\r  [dim]{msg}[/dim]  ", []))
                ui.print_success(f"Successfully indexed {total} files. The semantic_search tool is now ready!")
            
            else:
                ui.print_error(f"Unknown command: {cmd}  (type /help for list)")
            continue

        # ── AI message ────────────────────────────────────────────────────
        token_buffer = []
        stop_spinner = threading.Event()

        def on_token(t: str):
            token_buffer.append(t)

        def on_tool_call(name: str, params: dict):
            # Print accumulated AI text before tool call
            if token_buffer:
                ui.print_ai_response("".join(token_buffer))
                token_buffer.clear()
            ui.print_tool_call(name, params)

        def on_tool_result(name: str, result: str):
            ui.print_tool_result(name, result)

        try:
            with ui.stream_spinner("Thinking"):
                full = agent.chat(
                    raw,
                    on_token=on_token,
                    on_tool_call=on_tool_call,
                    on_tool_result=on_tool_result,
                )

            # Print remaining response text
            remaining = "".join(token_buffer)
            if remaining.strip():
                ui.print_ai_response(remaining)

        except KeyboardInterrupt:
            ui.print_info("Generation cancelled.")
        except Exception as e:
            ui.print_error(f"Error: {e}")


# ─── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="ebelbaca",
        description="Ebel & Baca - CLI: AI coding assistant powered by local Ollama models",
    )
    parser.add_argument(
        "--model", "-m",
        default=None,
        help="Ollama model name to use (default: auto-detect first installed model)"
    )
    parser.add_argument(
        "--url", "-u",
        default=OLLAMA_DEFAULT_URL,
        help=f"Ollama base URL (default: {OLLAMA_DEFAULT_URL})"
    )
    parser.add_argument(
        "--dir", "-d",
        default=os.getcwd(),
        help="Working directory (default: current directory)"
    )

    args = parser.parse_args()
    working_dir = os.path.abspath(args.dir)

    # Auto-detect model if not specified
    model = args.model
    if not model:
        try:
            import requests
            r = requests.get(f"{args.url}/api/tags", timeout=5)
            models = [m["name"] for m in r.json().get("models", [])]
            if models:
                model = models[0]
                ui.console.print(f"\n  [dim]Modell erkannt: [bold cyan]{model}[/bold cyan][/dim]\n", markup=True)
            else:
                ui.print_error("No Ollama models found. Run: ollama pull llama3.2")
                sys.exit(1)
        except Exception:
            ui.print_error(f"Could not reach Ollama at {args.url}. Is it running?")
            sys.exit(1)

    run(model=model, base_url=args.url, working_dir=working_dir)


if __name__ == "__main__":
    main()
