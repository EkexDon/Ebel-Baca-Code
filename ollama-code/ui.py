"""
ui.py – Rich-based terminal UI components for Ollama Code CLI.
"""

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner
from rich.table import Table
from rich.columns import Columns
from rich import box
import re

console = Console()

# ─── Color Theme ──────────────────────────────────────────────────────────────
CLR_BRAND   = "bright_cyan"
CLR_AI      = "cyan"
CLR_USER    = "bright_white"
CLR_TOOL    = "bright_yellow"
CLR_SUCCESS = "bright_green"
CLR_ERROR   = "bright_red"
CLR_DIM     = "dim white"
CLR_ACCENT  = "medium_purple1"


def print_header(model: str, working_dir: str):
    """Print the app header banner."""
    console.print()
    title = Text()
    title.append("E", style=f"bold {CLR_BRAND}")
    title.append("²", style=f"bold {CLR_ACCENT}")
    title.append(" Ebel & Baca", style=f"bold {CLR_BRAND}")
    title.append(" - CLI", style="bold white")
    title.append(f"  │  model: ", style=CLR_DIM)
    title.append(model, style=f"bold {CLR_ACCENT}")
    title.append(f"  │  dir: ", style=CLR_DIM)
    title.append(working_dir, style=CLR_DIM)

    console.print(Panel(
        title,
        border_style=CLR_BRAND,
        padding=(0, 2),
    ))
    console.print(
        f"  [{CLR_DIM}]Type your message below. Commands: /help /model /clear /dir /exit[/]",
        markup=True
    )
    console.print()


def print_help():
    """Print help panel."""
    table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    table.add_column("Command", style=f"bold {CLR_TOOL}")
    table.add_column("Description", style=CLR_DIM)
    rows = [
        ("/help",         "Show this help"),
        ("/model <name>", "Switch to a different Ollama model"),
        ("/models",       "List available Ollama models"),
        ("/clear",        "Clear conversation history"),
        ("/dir <path>",   "Change working directory"),
        ("/exit",         "Exit the app"),
        ("Ctrl+C",        "Cancel current generation"),
    ]
    for cmd, desc in rows:
        table.add_row(cmd, desc)
    console.print(Panel(table, title="[bold]Commands[/bold]", border_style=CLR_DIM))


def print_models(models: list[str]):
    """Print available models."""
    if not models:
        console.print(f"  [{CLR_ERROR}]No models found. Is Ollama running?[/]", markup=True)
        return
    console.print(f"\n  [{CLR_BRAND}]Available models:[/]\n", markup=True)
    for m in models:
        console.print(f"    [{CLR_ACCENT}]●[/] {m}", markup=True)
    console.print()


def print_tool_call(tool_name: str, params: dict):
    """Render a tool invocation card."""
    param_lines = "\n".join(
        f"  [dim]{k}[/dim]: {v}" for k, v in params.items()
    )
    text = Text.from_markup(param_lines) if param_lines else Text("(no params)", style="dim")
    console.print(Panel(
        text,
        title=f"[bold {CLR_TOOL}]⚙ tool: {tool_name}[/bold {CLR_TOOL}]",
        border_style=CLR_TOOL,
        padding=(0, 1),
        expand=False,
    ))


def print_tool_result(tool_name: str, result: str):
    """Render tool output – with syntax highlighting if it looks like code."""
    truncated = result if len(result) <= 2000 else result[:2000] + "\n... (truncated)"

    # Try to detect content type for highlighting
    lang = None
    if result.strip().startswith("{") or result.strip().startswith("["):
        lang = "json"
    elif "def " in result or "import " in result:
        lang = "python"
    elif "<html" in result.lower():
        lang = "html"

    if lang:
        content = Syntax(truncated, lang, theme="monokai", background_color="default", word_wrap=True)
    else:
        content = Text(truncated, style="white")

    console.print(Panel(
        content,
        title=f"[bold {CLR_SUCCESS}]✓ result: {tool_name}[/bold {CLR_SUCCESS}]",
        border_style=CLR_SUCCESS,
        padding=(0, 1),
    ))


def print_ai_response(text: str):
    """Render the final AI response with markdown + code block highlighting."""
    # Extract code blocks and render them with syntax highlighting
    code_block_re = re.compile(r"```(\w*)\n?(.*?)```", re.DOTALL)
    # Strip tool call blocks from display
    tool_block_re = re.compile(r"<<<TOOL>>>.*?<<<END>>>", re.DOTALL)
    clean = tool_block_re.sub("", text).strip()

    if not clean:
        return

    parts = code_block_re.split(clean)
    # parts: [text, lang, code, text, lang, code, ...]

    console.print()
    console.print(f"  [{CLR_AI}]✦[/]", markup=True, end=" ")

    i = 0
    while i < len(parts):
        segment = parts[i]
        if segment:
            # Render as markdown
            try:
                md = Markdown(segment)
                console.print(md, end="")
            except Exception:
                console.print(segment, end="")
        i += 1
        if i < len(parts):
            lang = parts[i] or "text"
            i += 1
            if i < len(parts):
                code = parts[i]
                i += 1
                try:
                    syntax = Syntax(code, lang, theme="monokai", background_color="default", word_wrap=True)
                    console.print(syntax)
                except Exception:
                    console.print(f"```{lang}\n{code}\n```")
    console.print()


def print_error(msg: str):
    console.print(f"\n  [{CLR_ERROR}]✗ {msg}[/]\n", markup=True)


def print_info(msg: str):
    console.print(f"\n  [{CLR_BRAND}]ℹ {msg}[/]\n", markup=True)


def print_success(msg: str):
    console.print(f"\n  [{CLR_SUCCESS}]✓ {msg}[/]\n", markup=True)


def stream_spinner(label: str = "Thinking"):
    """Returns a Live context manager with a spinner."""
    spinner = Spinner("dots", text=f"[{CLR_DIM}] {label}...[/]")
    return Live(spinner, console=console, refresh_per_second=12, transient=True)


def print_streaming_token(token: str, live_text_holder: list):
    """Accumulate tokens for display. Call print_ai_response when done."""
    live_text_holder.append(token)
