import sys

from rich.console import Console

from . import ui
from .providers import ClaudeProvider, CopilotProvider

console = Console()


def main():
    providers = [ClaudeProvider(), CopilotProvider()]

    console.clear()
    console.print("[dim]Detecting installed AIs...[/dim]")
    available = [p for p in providers if p.is_installed()]

    console.clear()

    if len(available) < 2:
        found = [p.name for p in available] or ["none"]
        console.print(
            f"[red]Need at least 2 AI CLIs installed. Found: {', '.join(found)}[/red]"
        )
        sys.exit(1)

    ui.print_header(available)

    destination = ui.select_destination(available)
    if destination is None:
        sys.exit(0)

    sources = [p for p in available if p.name != destination.name]
    console.print("[dim]Loading conversations...[/dim]")

    all_convs = []
    for source in sources:
        all_convs.extend(source.list_conversations())
    all_convs.sort(key=lambda c: c.created_at, reverse=True)

    if not all_convs:
        console.print("[yellow]No conversations found.[/yellow]")
        sys.exit(1)

    conv = ui.select_conversation(all_convs)
    if conv is None:
        sys.exit(0)

    console.print(f"\n[green]>> Transferring session to {destination.name}...[/green]")
    destination.launch_with_conversation(conv)


if __name__ == "__main__":
    main()
