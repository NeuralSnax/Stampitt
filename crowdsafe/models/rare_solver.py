"""
CrowdSafe Engine - Edge Case & Spontaneous Event Handler
Handles rare problems: gate load balancing, crowd rebound prediction,
spontaneous celebration protocols, medical emergency corridor routing,
and last-minute broadcast simulation.
"""

import heapq
import random
import time
from datetime import datetime
from collections import defaultdict

import numpy as np

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

console = Console()


# ============================================================================
# 1. Gate Load Balancer
# ============================================================================

def gate_load_balancer(gates):
    """
    Analyze gate capacities and current loads to recommend redistribution.

    Args:
        gates: List of dicts with keys: gate_id, name, capacity, current_load

    Returns:
        Dict with analysis and recommendations.
    """
    console.print("\n[bold cyan]=== Gate Load Balancer ===[/bold cyan]\n")

    table = Table(title="Current Gate Status", show_header=True, header_style="bold cyan")
    table.add_column("Gate")
    table.add_column("Capacity", justify="right")
    table.add_column("Current Load", justify="right")
    table.add_column("Utilization", justify="right")
    table.add_column("Status")

    utilization = []
    for gate in gates:
        cap = gate["capacity"]
        load = gate["current_load"]
        util = (load / cap * 100) if cap > 0 else 0
        utilization.append((gate, util))

        if util > 90:
            status = "[bold red]OVERLOADED[/bold red]"
        elif util > 70:
            status = "[yellow]HIGH[/yellow]"
        elif util > 40:
            status = "[green]NORMAL[/green]"
        else:
            status = "[bold green]UNDERUSED[/bold green]"

        table.add_row(
            gate["name"],
            f"{cap:,}",
            f"{load:,}",
            f"{util:.1f}%",
            status,
        )

    console.print(table)

    overloaded = [(g, u) for g, u in utilization if u > 90]
    underused = [(g, u) for g, u in utilization if u < 40]

    recommendations = []
    if overloaded and underused:
        console.print("\n[bold yellow]Redirection Recommendations:[/bold yellow]")
        for og, ou in overloaded:
            for ug, uu in underused:
                excess = og["current_load"] - int(og["capacity"] * 0.7)
                redirect = min(excess, int(ug["capacity"] * 0.6) - ug["current_load"])
                if redirect > 0:
                    rec = f"Redirect {redirect:,} people from [red]{og['name']}[/red] to [green]{ug['name']}[/green]"
                    recommendations.append(rec)
                    console.print(f"  → {rec}")

    if not recommendations:
        console.print("\n[green]No redirection needed. Gate loads are balanced.[/green]")

    return {
        "overloaded": [{"gate": g["name"], "utilization": round(u, 1)} for g, u in overloaded],
        "underused": [{"gate": g["name"], "utilization": round(u, 1)} for g, u in underused],
        "recommendations": recommendations,
    }


# ============================================================================
# 2. Crowd Rebound Predictor
# ============================================================================

def crowd_rebound_predictor(initial_density, decay_rate=0.08, noise_std=0.3, time_points=None):
    """
    Predict crowd density after dispersal using exponential decay + random noise.

    Args:
        initial_density: Starting density (people/sqm)
        decay_rate: Exponential decay constant per minute
        noise_std: Standard deviation of random noise
        time_points: List of minutes to predict (default: [5, 10, 15, 30])

    Returns:
        List of predicted densities at each time point.
    """
    console.print("\n[bold cyan]=== Crowd Rebound Predictor ===[/bold cyan]\n")
    console.print(f"[dim]Initial density: {initial_density:.2f} people/sqm[/dim]")
    console.print(f"[dim]Decay rate: {decay_rate}/min | Noise std: {noise_std}[/dim]\n")

    if time_points is None:
        time_points = [5, 10, 15, 30]

    predictions = []
    for t in time_points:
        decayed = initial_density * np.exp(-decay_rate * t)
        noise = np.random.normal(0, noise_std)
        predicted = max(0, decayed + noise)
        predictions.append({"time_min": t, "predicted_density": round(float(predicted), 2)})

    table = Table(title="Predicted Density After Dispersal", show_header=True, header_style="bold cyan")
    table.add_column("Time (min)", justify="center")
    table.add_column("Predicted Density", justify="right")
    table.add_column("Status")

    for pred in predictions:
        d = pred["predicted_density"]
        if d < 2:
            status = "[green]SAFE[/green]"
        elif d < 4:
            status = "[green_yellow]COMFORTABLE[/green_yellow]"
        elif d < 5:
            status = "[yellow]CAUTION[/yellow]"
        elif d < 7:
            status = "[red]WARNING[/red]"
        else:
            status = "[bold red]CRITICAL[/bold red]"

        table.add_row(f"t+{pred['time_min']}", f"{d:.2f}", status)

    console.print(table)

    rebound_risk = predictions[-1]["predicted_density"] > 2
    if rebound_risk:
        console.print("\n[bold yellow]⚠ Rebound risk detected: crowd may re-cluster after initial dispersal.[/bold yellow]")
    else:
        console.print("\n[green]✓ Crowd dispersal expected to be stable.[/green]")

    return predictions


# ============================================================================
# 3. Spontaneous Celebration Protocol
# ============================================================================

SPONTANEOUS_PROTOCOLS = {
    "sports_victory_night": {
        "name": "Sports Victory Night",
        "crowd_surge_estimate": 35000,
        "gate_closures": ["Gate D", "Gate E"],
        "alert_message": "SPORTS VICTORY DETECTED: Expect massive spontaneous gathering. Activate surge protocol immediately.",
        "sop_steps": [
            "Deploy additional barriers at main entry points",
            "Activate all medical standby teams",
            "Open overflow parking areas",
            "Coordinate with traffic police for road closures",
            "Enable real-time density monitoring on all zones",
            "Broadcast crowd management advisories via social media",
        ],
    },
    "political_win": {
        "name": "Political Victory Celebration",
        "crowd_surge_estimate": 25000,
        "gate_closures": ["Gate C", "Gate E"],
        "alert_message": "POLITICAL VICTORY ANNOUNCEMENT: Large spontaneous gathering expected. Activate political event protocol.",
        "sop_steps": [
            "Secure all government buildings in vicinity",
            "Deploy riot control units as precaution",
            "Establish emergency corridors",
            "Monitor social media for rally points",
            "Coordinate with political party organizers",
        ],
    },
    "religious_announcement": {
        "name": " Religious Announcement Response",
        "crowd_surge_estimate": 50000,
        "gate_closures": ["Gate B", "Gate D", "Gate E"],
        "alert_message": "RELIGIOUS ANNOUNCEMENT: Mass gathering expected. Activate religious event emergency protocol.",
        "sop_steps": [
            "Deploy maximum barrier coverage",
            "Activate all medical teams and field hospitals",
            "Establish prayer area crowd management zones",
            "Coordinate with religious leaders for orderly dispersal",
            "Set up water and first aid stations",
            "Enable 24/7 monitoring until crowd fully disperses",
        ],
    },
}


def activate_protocol(protocol_name):
    """
    Activate a spontaneous celebration protocol by name.

    Args:
        protocol_name: One of 'sports_victory_night', 'political_win', 'religious_announcement'

    Returns:
        Protocol dict if found, None otherwise.
    """
    console.print("\n[bold cyan]=== Spontaneous Celebration Protocol ===[/bold cyan]\n")

    if protocol_name not in SPONTANEOUS_PROTOCOLS:
        console.print(f"[bold red]Unknown protocol: {protocol_name}[/bold red]")
        console.print(f"Available: {', '.join(SPONTANEOUS_PROTOCOLS.keys())}")
        return None

    protocol = SPONTANEOUS_PROTOCOLS[protocol_name]

    alert_panel = Panel(
        Text(protocol["alert_message"], style="bold red"),
        title="[bold red]PROTOCOL ACTIVATED[/bold red]",
        border_style="red",
    )
    console.print(alert_panel)

    console.print(f"\n[bold]Protocol:[/bold] {protocol['name']}")
    console.print(f"[bold]Estimated Crowd Surge:[/bold] +{protocol['crowd_surge_estimate']:,} people")
    console.print(f"[bold]Recommended Gate Closures:[/bold] {', '.join(protocol['gate_closures'])}")

    console.print("\n[bold]SOP Steps to Activate:[/bold]")
    for i, step in enumerate(protocol["sop_steps"], 1):
        console.print(f"  {i}. {step}")

    console.print(f"\n[bold green]Protocol '{protocol_name}' is now ACTIVE.[/bold green]")

    return protocol


# ============================================================================
# 4. Medical Emergency Corridor (BFS/Dijkstra)
# ============================================================================

def find_emergency_corridor(zone_map, incident_zone, exit_zone):
    """
    Find shortest clear path from incident zone to exit using Dijkstra.

    Args:
        zone_map: Dict of zone connections with weights.
                  Format: {"ZoneA": {"ZoneB": weight, "ZoneC": weight}, ...}
        incident_zone: Starting zone (where incident occurred)
        exit_zone: Target zone (exit/ambulance point)

    Returns:
        Dict with path, total_distance, and turn-by-turn directions.
    """
    console.print("\n[bold cyan]=== Medical Emergency Corridor ===[/bold cyan]\n")

    if incident_zone not in zone_map:
        console.print(f"[bold red]Incident zone '{incident_zone}' not found in zone map.[/bold red]")
        return None

    distances = {zone: float("inf") for zone in zone_map}
    distances[incident_zone] = 0
    previous = {zone: None for zone in zone_map}
    pq = [(0, incident_zone)]
    visited = set()

    while pq:
        current_dist, current = heapq.heappop(pq)

        if current in visited:
            continue
        visited.add(current)

        if current == exit_zone:
            break

        for neighbor, weight in zone_map.get(current, {}).items():
            if neighbor in visited:
                continue
            new_dist = current_dist + weight
            if new_dist < distances.get(neighbor, float("inf")):
                distances[neighbor] = new_dist
                previous[neighbor] = current
                heapq.heappush(pq, (new_dist, neighbor))

    if distances.get(exit_zone, float("inf")) == float("inf"):
        console.print(f"[bold red]No path found from {incident_zone} to {exit_zone}.[/bold red]")
        return None

    path = []
    current = exit_zone
    while current is not None:
        path.append(current)
        current = previous[current]
    path.reverse()

    console.print(f"[bold]Incident Zone:[/bold] {incident_zone}")
    console.print(f"[bold]Exit/Ambulance Point:[/bold] {exit_zone}")
    console.print(f"[bold]Total Distance:[/bold] {distances[exit_zone]:.1f} units\n")

    console.print("[bold]Turn-by-Turn Corridor Routing:[/bold]")
    for i in range(len(path) - 1):
        src = path[i]
        dst = path[i + 1]
        weight = zone_map[src][dst]
        direction = "→" if i < len(path) - 2 else "🚑 EXIT"
        console.print(f"  Step {i + 1}: {src} {direction} {dst} (distance: {weight:.1f})")

    console.print(f"\n[bold green]✓ Clear corridor established. Total distance: {distances[exit_zone]:.1f} units[/bold green]")

    return {
        "path": path,
        "total_distance": distances[exit_zone],
        "steps": len(path) - 1,
    }


# ============================================================================
# 5. Last-Minute Broadcast Simulator
# ============================================================================

def broadcast_simulator(alert_message, target_group, num_attendees):
    """
    Simulate sending an emergency broadcast to attendees.

    Args:
        alert_message: The alert text to send
        target_group: Description of target group
        num_attendees: Number of attendees to simulate sending to

    Returns:
        Dict with delivery statistics.
    """
    console.print("\n[bold cyan]=== Last-Minute Broadcast Simulator ===[/bold cyan]\n")

    alert_panel = Panel(
        Text(alert_message, style="bold yellow"),
        title="[bold]BROADCAST MESSAGE[/bold]",
        border_style="yellow",
    )
    console.print(alert_panel)

    console.print(f"\n[bold]Target Group:[/bold] {target_group}")
    console.print(f"[bold]Total Attendees:[/bold] {num_attendees:,}\n")

    console.print("[dim]Simulating broadcast delivery...[/dim]\n")

    delivered = 0
    failed = 0
    pending = 0
    delivery_log = []

    for i in range(num_attendees):
        rand = random.random()
        if rand < 0.85:
            status = "DELIVERED"
            delivered += 1
        elif rand < 0.95:
            status = "PENDING"
            pending += 1
        else:
            status = "FAILED"
            failed += 1

        delivery_log.append(
            {
                "attendee_id": f"ATT{i + 1:05d}",
                "status": status,
                "timestamp": datetime.now().isoformat(),
            }
        )

        if i % max(1, num_attendees // 10) == 0 or i == num_attendees - 1:
            progress = (i + 1) / num_attendees * 100
            console.print(f"\r  Progress: {progress:.0f}% ({i + 1}/{num_attendees})", end="")
            time.sleep(0.02)

    console.print("")

    delivery_rate = (delivered / num_attendees * 100) if num_attendees > 0 else 0

    stats_table = Table(title="Broadcast Delivery Summary", show_header=True, header_style="bold cyan")
    stats_table.add_column("Status")
    stats_table.add_column("Count", justify="right")
    stats_table.add_column("Percentage", justify="right")

    stats_table.add_row("[green]Delivered[/green]", f"{delivered:,}", f"{delivery_rate:.1f}%")
    stats_table.add_row("[yellow]Pending[/yellow]", f"{pending:,}", f"{(pending / num_attendees * 100):.1f}%")
    stats_table.add_row("[red]Failed[/red]", f"{failed:,}", f"{(failed / num_attendees * 100):.1f}%")
    stats_table.add_row("[bold]Total[/bold]", f"{num_attendees:,}", "100.0%")

    console.print(stats_table)

    if delivery_rate < 80:
        console.print("\n[bold red]⚠ Low delivery rate! Consider alternative communication channels.[/bold red]")
    elif delivery_rate < 95:
        console.print("\n[bold yellow]⚠ Some messages pending. Monitor for completion.[/bold yellow]")
    else:
        console.print("\n[bold green]✓ Broadcast delivery successful.[/bold green]")

    return {
        "alert_message": alert_message,
        "target_group": target_group,
        "total": num_attendees,
        "delivered": delivered,
        "failed": failed,
        "pending": pending,
        "delivery_rate": round(delivery_rate, 1),
        "delivery_log": delivery_log,
    }


# ============================================================================
# Main entry point for rare solver panel
# ============================================================================

def run_rare_solver():
    """Run all rare problem solver demonstrations."""
    console.print("\n[bold cyan]╔══════════════════════════════════════════╗[/bold cyan]")
    console.print("[bold cyan]║     CrowdSafe Rare Problem Solver        ║[/bold cyan]")
    console.print("[bold cyan]╚══════════════════════════════════════════╝[/bold cyan]")

    gates = [
        {"gate_id": "G1", "name": "Gate A - Main", "capacity": 5000, "current_load": 4800},
        {"gate_id": "G2", "name": "Gate B - VIP", "capacity": 2000, "current_load": 1900},
        {"gate_id": "G3", "name": "Gate C - General", "capacity": 4000, "current_load": 1200},
        {"gate_id": "G4", "name": "Gate D - Emergency", "capacity": 3000, "current_load": 500},
        {"gate_id": "G5", "name": "Gate E - Staff", "capacity": 1500, "current_load": 200},
    ]
    gate_load_balancer(gates)

    crowd_rebound_predictor(initial_density=6.5, decay_rate=0.08, time_points=[5, 10, 15, 30])

    activate_protocol("sports_victory_night")

    zone_map = {
        "FIELD": {"STANDS_N": 2.0, "STANDS_S": 2.5, "GATE_A": 5.0, "GATE_C": 4.0},
        "STANDS_N": {"FIELD": 2.0, "GATE_A": 3.0, "GATE_B": 2.5},
        "STANDS_S": {"FIELD": 2.5, "GATE_C": 2.0, "GATE_D": 3.5},
        "GATE_A": {"STANDS_N": 3.0, "FIELD": 5.0, "PARKING": 2.0, "EXIT_AMBULANCE": 4.0},
        "GATE_B": {"STANDS_N": 2.5, "EXIT_AMBULANCE": 3.0},
        "GATE_C": {"STANDS_S": 2.0, "FIELD": 4.0, "GATE_D": 1.5},
        "GATE_D": {"STANDS_S": 3.5, "GATE_C": 1.5, "EXIT_AMBULANCE": 2.5},
        "GATE_E": {"PARKING": 1.0, "EXIT_AMBULANCE": 5.0},
        "PARKING": {"GATE_A": 2.0, "GATE_E": 1.0, "EXIT_AMBULANCE": 3.0},
        "EXIT_AMBULANCE": {"GATE_A": 4.0, "GATE_B": 3.0, "GATE_D": 2.5, "GATE_E": 5.0, "PARKING": 3.0},
    }
    find_emergency_corridor(zone_map, "FIELD", "EXIT_AMBULANCE")

    broadcast_simulator(
        alert_message="EMERGENCY: Please exit through Gates A and C in an orderly manner. Follow staff instructions. Do not run.",
        target_group="All event attendees",
        num_attendees=500,
    )


if __name__ == "__main__":
    run_rare_solver()
