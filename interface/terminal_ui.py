from rich.console import Console
from rich.panel import Panel
from rich.live import Live
from rich.spinner import Spinner
from rich.text import Text
from rich.columns import Columns
import platform

console = Console()

def banner():
    console.print(Panel.fit(
        "[bold cyan]███╗   ██╗ ██████╗ ██╗███████╗██╗   ██╗[/bold cyan]\n"
        "[bold cyan]████╗  ██║██╔═══██╗██║██╔════╝╚██╗ ██╔╝[/bold cyan]\n"
        "[bold cyan]██╔██╗ ██║██║   ██║██║███████╗ ╚████╔╝ [/bold cyan]\n"
        "[bold cyan]██║╚██╗██║██║   ██║██║╚════██║  ╚██╔╝  [/bold cyan]\n"
        "[bold cyan]██║ ╚████║╚██████╔╝██║███████║   ██║   [/bold cyan]\n"
        "[bold cyan]╚═╝  ╚═══╝ ╚═════╝ ╚═╝╚══════╝   ╚═╝  [/bold cyan]\n"
        "[dim cyan]           H E A R T[/dim cyan]\n\n"
        "[dim]Personal Cognitive AI  •  v1.0  •  "
        f"{platform.system()}[/dim]\n"
        "[dim]Type anything. Say 'exit' to quit. "
        "'help' for commands.[/dim]",
        border_style="cyan",
        padding=(1, 4)
    ))

def thinking_spinner(message: str = "Thinking"):
    return console.status(
        f"[cyan]{message}...[/cyan]",
        spinner="dots"
    )

def print_response(text: str):
    console.print(f"\n[bold cyan]Noisy Heart →[/bold cyan] ", end="")

def print_action(action: str, detail: str = ""):
    console.print(
        f"[yellow]⚡ {action}[/yellow]"
        f"[dim] {detail}[/dim]"
    )

def print_success(message: str):
    console.print(f"[green]✓ {message}[/green]")

def print_error(message: str):
    console.print(f"[red]✗ {message}[/red]")

def print_blocked(message: str):
    console.print(
        Panel(f"[red bold]🛡 BLOCKED[/red bold]\n[red]{message}[/red]",
              border_style="red")
    )

def print_plan(steps: list):
    console.print("\n[cyan bold]📋 Plan:[/cyan bold]")
    for i, step in enumerate(steps):
        # Auto-fill step numbers and descriptions if the LLM forgets them
        step_num = step.get("step", i + 1)
        desc = step.get("desc", step.get("description", "Executing action"))
        action = step.get("action", "UNKNOWN")
        
        status = "[red]BLOCKED[/red]" if step.get("blocked") else "[green]OK[/green]"
        console.print(
            f"  [dim]{step_num}.[/dim] "
            f"[white]{desc}[/white] "
            f"[dim]({action})[/dim] {status}"
        )

def get_input() -> str:
    return console.input("\n[bold green]You →[/bold green] ").strip()

def print_help():
    console.print(Panel(
        "[cyan bold]What Noisy Heart can do:[/cyan bold]\n\n"
        "[white]• Open any app:[/white] [dim]open chrome / launch spotify[/dim]\n"
        "[white]• Control media:[/white] [dim]play / pause / next / volume up[/dim]\n"
        "[white]• Focus window:[/white] [dim]focus on chrome[/dim]\n"
        "[white]• System info:[/white] [dim]how much RAM am I using[/dim]\n"
        "[white]• File ops:[/white]    [dim]find all PDFs in Downloads[/dim]\n"
        "[white]• Web tasks:[/white]   [dim]open youtube / search for X[/dim]\n"
        "[white]• Remember:[/white]    [dim]remember I prefer dark mode[/dim]\n"
        "[white]• Multi-step:[/white]  [dim]open yt and play lo-fi music[/dim]\n"
        "[white]• Any question:[/white][dim]anything you'd ask ChatGPT[/dim]\n\n"
        "[dim]Move mouse to top-left corner = emergency stop[/dim]",
        border_style="cyan",
        title="[cyan]Help[/cyan]"
    ))