import sys
import time

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from . import ui
from .providers import ClaudeProvider, CopilotProvider

console = Console(legacy_windows=False)


def main():
    providers = [ClaudeProvider(), CopilotProvider()]

    console.clear()

    available = []
    with Progress(
        SpinnerColumn(spinner_name="dots", style=f"bold {ui.ORANGE}"),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Scanning for AI providers…", total=None)
        for p in providers:
            if p.is_installed():
                available.append(p)
            time.sleep(0.18)

    if len(available) < 2:
        found = [p.name for p in available] or ["none"]
        console.print(
            f"\n  [bold red]✗[/bold red]  Need at least 2 AI CLIs installed.\n"
            f"     Found: [yellow]{', '.join(found)}[/yellow]\n"
        )
        sys.exit(1)

    ui.print_header(available)

    destination = ui.select_destination(available)
    if destination is None:
        sys.exit(0)

    sources = [p for p in available if p.name != destination.name]

    all_convs = []
    with Progress(
        SpinnerColumn(spinner_name="dots", style=f"bold {ui.ORANGE}"),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        names = ", ".join(s.name for s in sources)
        progress.add_task(f"Loading conversations from {names}…", total=None)
        for source in sources:
            all_convs.extend(source.list_conversations())

    all_convs.sort(key=lambda c: c.created_at, reverse=True)

    if not all_convs:
        console.print("\n  [bold yellow]⚠[/bold yellow]  No conversations found.\n")
        sys.exit(1)

    conv = ui.select_conversation(all_convs)
    if conv is None:
        sys.exit(0)

    color = ui._ai_color(destination.name)
    icon = ui._ai_icon(destination.name)
    console.print(
        f"  [bold {ui.ORANGE}]→[/bold {ui.ORANGE}]  Launching "
        f"[bold {color}]{icon} {destination.name}[/bold {color}]…\n"
    )

    destination.launch_with_conversation(conv)


if __name__ == "__main__":
    main()
