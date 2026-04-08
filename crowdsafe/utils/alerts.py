import sys
import os
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
console = Console(force_terminal=True, legacy_windows=False, color_system="truecolor")

DENSITY_THRESHOLDS = {
    "SAFE": (0, 2),
    "COMFORTABLE": (2, 4),
    "CAUTION": (4, 5),
    "WARNING": (5, 7),
    "CRITICAL": (7, float("inf")),
}

DENSITY_COLORS = {
    "SAFE": "green",
    "COMFORTABLE": "green",
    "CAUTION": "yellow",
    "WARNING": "red",
    "CRITICAL": "bold red",
}

DENSITY_EMOJI = {
    "SAFE": "[green]OK[/green]",
    "COMFORTABLE": "[green_yellow]OK[/green_yellow]",
    "CAUTION": "[yellow]CAUTION[/yellow]",
    "WARNING": "[red]WARNING[/red]",
    "CRITICAL": "[bold red]CRITICAL[/bold red]",
}


def get_density_status(density):
    """Return status label and color for a given density value."""
    for status, (low, high) in DENSITY_THRESHOLDS.items():
        if low <= density < high:
            return status, DENSITY_COLORS[status]
    return "CRITICAL", "bold red"


def print_alert(zone_name, density, status):
    """Print a formatted alert when a zone crosses a threshold."""
    if status in ("WARNING", "CRITICAL"):
        alert = Panel(
            Text(
                f"[bold]{status}[/bold] in {zone_name}\n"
                f"Density: {density:.2f} people/sqm\n"
                f"{'EMERGENCY PROTOCOL TRIGGERED' if status == 'CRITICAL' else 'Alert authorities immediately'}",
                style="red",
            ),
            title="[bold red]ALERT[/bold red]",
            border_style="red",
        )
        console.print(alert)


def print_sop_warning(missing_sops):
    """Print warning for incomplete SOP items."""
    if not missing_sops:
        return
    sop_text = "\n".join(f"  [red]X[/red] {sop}" for sop in missing_sops)
    panel = Panel(
        Text(f"[bold]Incomplete SOP Items:[/bold]\n{sop_text}\n\n[yellow]Warning: Event should not proceed until SOPs are completed.[/yellow]", style="yellow"),
        title="[bold yellow]SOP ENFORCEMENT WARNING[/bold yellow]",
        border_style="yellow",
    )
    console.print(panel)


def print_risk_banner(score, level):
    """Print a colored risk level banner."""
    color_map = {
        "LOW": "green",
        "MEDIUM": "yellow",
        "HIGH": "red",
        "CRITICAL": "bold red",
    }
    color = color_map.get(level, "white")
    banner = Panel(
        Text(
            f"Risk Score: [bold]{score:.1f}/100[/bold]\n"
            f"Risk Level: [{color}][bold]{level}[/{color}][bold]\n"
            f"{'[bold red]AUTO-FLAGGED: Immediate attention required[/bold red]' if level in ('HIGH', 'CRITICAL') else ''}",
            style=color,
        ),
        title="[bold]RISK ASSESSMENT RESULT[/bold]",
        border_style=color,
    )
    console.print(banner)
