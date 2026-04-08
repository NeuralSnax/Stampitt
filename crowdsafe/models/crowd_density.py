"""
CrowdSafe Engine - Real-Time Crowd Density Simulator & Analyzer
Simulates crowd density readings across venue zones with live dashboard updates.
"""

import copy
import random
import time
from datetime import datetime

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from crowdsafe.utils.mock_data import generate_zone_configs
from crowdsafe.utils.alerts import get_density_status, print_alert, DENSITY_EMOJI

console = Console()


def compute_density(people, area_sqm):
    """Compute density as people per square meter."""
    return people / area_sqm if area_sqm > 0 else 0


def simulate_density_tick(zones, variance_range=200):
    """Apply random variance to zone crowd counts for one simulation tick."""
    updated = []
    for zone in zones:
        new_people = max(10, zone["current_people_count"] + random.randint(-variance_range, variance_range))
        zone["current_people_count"] = new_people
        density = compute_density(new_people, zone["area_sqm"])
        status, color = get_density_status(density)
        updated.append(
            {
                "zone_id": zone["zone_id"],
                "name": zone["name"],
                "area_sqm": zone["area_sqm"],
                "people": new_people,
                "density": round(density, 2),
                "status": status,
                "color": color,
            }
        )
    return updated


def build_dashboard_table(zone_readings, tick, timestamp):
    """Build a rich Table for the live dashboard."""
    table = Table(title=f"Crowd Density Monitor — Tick {tick} | {timestamp}", show_header=True, header_style="bold cyan")
    table.add_column("Zone", style="cyan")
    table.add_column("Area (sqm)", justify="right")
    table.add_column("People", justify="right")
    table.add_column("Density", justify="right")
    table.add_column("Status", justify="center")

    for z in zone_readings:
        status_display = DENSITY_EMOJI.get(z["status"], z["status"])
        table.add_row(
            z["name"],
            str(z["area_sqm"]),
            f"{z['people']:,}",
            f"{z['density']:.2f}",
            status_display,
        )

    return table


def run_density_monitor(duration_ticks=10, tick_interval=2, zones=None):
    """
    Run a live crowd density monitoring simulation.

    Args:
        duration_ticks: Number of simulation ticks
        tick_interval: Seconds between ticks
        zones: Optional zone configuration list

    Returns:
        Full density log for post-incident analysis
    """
    if zones is None:
        zones = generate_zone_configs()

    working_zones = copy.deepcopy(zones)
    density_log = []

    console.print("\n[bold cyan]=== CrowdSafe Live Crowd Density Monitor ===[/bold cyan]\n")
    console.print(f"[dim]Simulating {duration_ticks} ticks at {tick_interval}s intervals...[/dim]\n")

    for tick in range(duration_ticks):
        timestamp = datetime.now().strftime("%H:%M:%S")
        readings = simulate_density_tick(working_zones)

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "tick": tick,
            "zones": readings,
        }
        density_log.append(log_entry)

        table = build_dashboard_table(readings, tick, timestamp)
        console.print(table)

        for z in readings:
            if z["status"] in ("WARNING", "CRITICAL"):
                print_alert(z["name"], z["density"], z["status"])

        if tick < duration_ticks - 1:
            console.print(f"\n[dim]Next update in {tick_interval}s...[/dim]\n")
            time.sleep(tick_interval)

    console.print("\n[bold green]Monitoring session complete.[/bold green]")
    console.print(f"[dim]Total readings logged: {len(density_log)}[/dim]\n")

    return density_log


if __name__ == "__main__":
    log = run_density_monitor(duration_ticks=5, tick_interval=1)

    console.print("\n[bold]Summary of Critical Events:[/bold]")
    critical_count = 0
    for entry in log:
        for z in entry["zones"]:
            if z["status"] in ("WARNING", "CRITICAL"):
                console.print(f"  [red]{entry['timestamp']} - {z['name']}: {z['density']:.2f} ({z['status']})[/red]")
                critical_count += 1
    if critical_count == 0:
        console.print("  [green]No critical events detected.[/green]")
