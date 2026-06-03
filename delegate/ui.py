import sys
from typing import List, Optional

import readchar
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from .providers.base import AIProvider, Conversation

console = Console()


def _select(prompt: str, choices: list, values: list) -> Optional[object]:
    n = len(choices)
    if n == 0:
        return None

    sel = 0
    scroll = 0
    WIN = min(n, 14)

    def make_display() -> Text:
        nonlocal scroll
        if sel < scroll:
            scroll = sel
        elif sel >= scroll + WIN:
            scroll = sel - WIN + 1

        text = Text()
        for i in range(scroll, min(scroll + WIN, n)):
            if i == sel:
                text.append(f"> {choices[i]}\n", style="green")
            else:
                text.append(f"  {choices[i]}\n")
        if n > WIN:
            text.append(f"  {scroll + 1}-{min(scroll + WIN, n)}/{n}\n", style="dim")
        return text

    console.print(f"\n[bold]? {prompt}[/bold]")

    with Live(make_display(), console=console, auto_refresh=False) as live:
        while True:
            try:
                key = readchar.readkey()
            except KeyboardInterrupt:
                console.print()
                return None

            if key == readchar.key.UP:
                sel = max(0, sel - 1)
            elif key == readchar.key.DOWN:
                sel = min(n - 1, sel + 1)
            elif key in (readchar.key.ENTER, "\r", "\n"):
                live.update(Text(f"> {choices[sel]}\n", style="green"), refresh=True)
                return values[sel]
            elif key in (readchar.key.ESC, readchar.key.CTRL_C):
                console.print()
                return None
            else:
                continue

            live.update(make_display(), refresh=True)


def print_header(available: List[AIProvider]) -> None:
    parts = "   ".join(f"[green]{p.name} (ok)[/green]" for p in available)
    console.print(Panel(Text.from_markup(parts), title="[bold]delegate[/bold]", expand=False))


def select_destination(available: List[AIProvider]) -> Optional[AIProvider]:
    labels = [p.name for p in available]
    return _select("Which AI do you want to use?", labels, available)


def select_conversation(convs: List[Conversation]) -> Optional[Conversation]:
    labels = [f"[{c.source_ai}]  {c.created_at[:10]}  {c.title[:55]}" for c in convs]
    return _select("Select conversation:", labels, convs)
