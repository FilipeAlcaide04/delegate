import sys
from typing import Callable, List, Optional

import readchar
from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from .providers.base import AIProvider, Conversation

console = Console(legacy_windows=False)

ORANGE = "#CC785C"
GH_BLUE = "#58A6FF"
WIN = 14  # max visible rows in selector


def _ai_color(name: str) -> str:
    n = name.lower()
    if "claude" in n:
        return ORANGE
    if "copilot" in n:
        return GH_BLUE
    return "white"


def _ai_icon(name: str) -> str:
    n = name.lower()
    if "claude" in n:
        return "◆"
    if "copilot" in n:
        return "✦"
    return "◉"


def _source_badge(source_ai: str) -> str:
    n = source_ai.lower()
    if "claude" in n:
        return "CLAUDE "
    if "copilot" in n:
        return "COPILOT"
    return source_ai[:7].ljust(7)


def _hints() -> Text:
    t = Text()
    t.append("  ↑↓ ", style="bold white")
    t.append("navigate   ", style="dim")
    t.append("↵ ", style="bold white")
    t.append("select   ", style="dim")
    t.append("esc ", style="bold white")
    t.append("cancel", style="dim")
    return t


def print_header(available: List[AIProvider]) -> None:
    t = Text(justify="center")
    t.append("\n ◈  ", style=f"bold {ORANGE}")
    t.append("DELEGATE", style="bold white")
    t.append("  ◈ \n\n", style=f"bold {ORANGE}")
    t.append("Move conversations between AI CLIs\n\n", style="dim")

    for i, p in enumerate(available):
        if i:
            t.append("     ")
        color = _ai_color(p.name)
        t.append(f"{_ai_icon(p.name)} ", style=f"bold {color}")
        t.append(p.name, style="bold white")
        t.append(" ✓", style="bold green")
    t.append("\n")

    console.print(Panel(Align(t, align="center"), border_style=ORANGE, padding=(0, 4)))
    console.print()


def _selector(
    title: str,
    n: int,
    render_row: Callable[[Text, int, bool], None],
    confirm_text: Callable[[int], str],
    count_label: str = "",
) -> Optional[int]:
    sel = 0
    scroll = 0
    win = min(n, WIN)

    def make_panel() -> Panel:
        nonlocal scroll
        if sel < scroll:
            scroll = sel
        elif sel >= scroll + win:
            scroll = sel - win + 1

        body = Text(no_wrap=True, overflow="ellipsis")
        body.append("\n")
        for i in range(scroll, min(scroll + win, n)):
            render_row(body, i, i == sel)
        body.append("\n")

        if n > win:
            body.append(
                f"  {scroll + 1}–{min(scroll + win, n)} of {n}",
                style="dim italic",
            )
            body.append("\n\n")

        body.append_text(_hints())
        body.append("\n")

        panel_title = f"[bold white]{title}[/bold white]"
        if count_label:
            panel_title += f"  [dim]{count_label}[/dim]"

        return Panel(
            body,
            title=panel_title,
            title_align="left",
            border_style=ORANGE,
            padding=(0, 1),
        )

    with Live(make_panel(), console=console, auto_refresh=False) as live:
        while True:
            try:
                key = readchar.readkey()
            except KeyboardInterrupt:
                return None

            if key in (readchar.key.UP, "k"):
                sel = (sel - 1) % n
            elif key in (readchar.key.DOWN, "j"):
                sel = (sel + 1) % n
            elif key in (readchar.key.ENTER, "\r", "\n"):
                live.stop()
                console.print(f"  [bold {ORANGE}]❯[/bold {ORANGE}]  {confirm_text(sel)}")
                console.print()
                return sel
            elif key in (readchar.key.ESC, readchar.key.CTRL_C):
                console.print()
                return None

            live.update(make_panel(), refresh=True)


def select_destination(available: List[AIProvider]) -> Optional[AIProvider]:
    def render_row(t: Text, i: int, selected: bool) -> None:
        p = available[i]
        color = _ai_color(p.name)
        icon = _ai_icon(p.name)
        if selected:
            t.append("  ❯  ", style=f"bold {ORANGE}")
            t.append(f"{icon} ", style=f"bold {color}")
            t.append(f"{p.name}\n", style=f"bold {ORANGE}")
        else:
            t.append("     ")
            t.append(f"{icon} ", style=f"dim {color}")
            t.append(f"{p.name}\n", style="white")

    def confirm(i: int) -> str:
        p = available[i]
        color = _ai_color(p.name)
        icon = _ai_icon(p.name)
        return f"[bold {color}]{icon} {p.name}[/bold {color}]"

    idx = _selector("Select destination AI", len(available), render_row, confirm)
    return available[idx] if idx is not None else None


def select_conversation(convs: List[Conversation]) -> Optional[Conversation]:
    def render_row(t: Text, i: int, selected: bool) -> None:
        c = convs[i]
        color = _ai_color(c.source_ai)
        icon = _ai_icon(c.source_ai)
        badge = _source_badge(c.source_ai)
        date = c.created_at[:10]
        msgs = len(c.messages)
        title = c.title[:48] + ("…" if len(c.title) > 48 else "")

        if selected:
            t.append("  ❯  ", style=f"bold {ORANGE}")
            t.append(f"{icon} ", style=f"bold {color}")
            t.append(f"{badge}  ", style=f"bold {color}")
            t.append(f"{date}  ", style="dim")
            t.append(f"({msgs:2d} msgs)  ", style="dim")
            t.append(f"{title}\n", style=f"bold {ORANGE}")
        else:
            t.append("     ")
            t.append(f"{icon} ", style=f"dim {color}")
            t.append(f"{badge}  ", style=f"dim {color}")
            t.append(f"{date}  ", style="dim")
            t.append(f"({msgs:2d} msgs)  ", style="dim")
            t.append(f"{title}\n", style="white")

    def confirm(i: int) -> str:
        c = convs[i]
        color = _ai_color(c.source_ai)
        icon = _ai_icon(c.source_ai)
        badge = _source_badge(c.source_ai)
        title = c.title[:60] + ("…" if len(c.title) > 60 else "")
        return (
            f"[bold {color}]{icon} {badge}[/bold {color}]"
            f"  [bold white]{title}[/bold white]"
        )

    idx = _selector(
        "Select conversation",
        len(convs),
        render_row,
        confirm,
        count_label=f"{len(convs)} found",
    )
    return convs[idx] if idx is not None else None
