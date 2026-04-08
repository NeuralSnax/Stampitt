"""
CrowdSafe Engine - Pre-Event Risk Scoring Model
Evaluates crowd safety risk before an event based on venue, crowd, and SOP parameters.
"""

from datetime import datetime
from crowdsafe.utils.alerts import print_risk_banner, print_sop_warning

EVENT_TYPE_WEIGHTS = {
    "spontaneous": 30,
    "religious": 20,
    "concert": 15,
    "sports": 10,
    "political": 10,
}

CROWD_RATIO_BASE = [
    (0.6, 10),
    (0.75, 30),
    (0.9, 55),
    (1.0, 75),
    (float("inf"), 95),
]


def calculate_risk_score(
    venue_name,
    gps_lat,
    gps_lon,
    expected_crowd,
    venue_capacity,
    event_type,
    has_permission,
    emergency_contacts,
    barriers_setup,
    medical_team_present,
    exit_drill_done,
):
    """
    Calculate a comprehensive risk score for a planned event.

    Returns a dict with full breakdown including score, level, and flags.
    """
    crowd_ratio = expected_crowd / venue_capacity if venue_capacity > 0 else float("inf")

    base_score = 95
    for threshold, score in CROWD_RATIO_BASE:
        if crowd_ratio < threshold:
            base_score = score
            break

    event_weight = EVENT_TYPE_WEIGHTS.get(event_type.lower(), 10)

    no_permission_penalty = 0 if has_permission else 25

    sop_items = {
        "barriers_setup": barriers_setup,
        "medical_team_present": medical_team_present,
        "exit_drill_done": exit_drill_done,
    }
    missing_sops = [name for name, done in sop_items.items() if not done]
    sop_penalty = len(missing_sops) * 5

    final_score = min(100, base_score + event_weight + no_permission_penalty + sop_penalty)

    if final_score <= 30:
        risk_level = "LOW"
    elif final_score <= 55:
        risk_level = "MEDIUM"
    elif final_score <= 75:
        risk_level = "HIGH"
    else:
        risk_level = "CRITICAL"

    auto_flag = risk_level in ("HIGH", "CRITICAL")

    result = {
        "timestamp": datetime.now().isoformat(),
        "venue_name": venue_name,
        "gps": {"lat": gps_lat, "lon": gps_lon},
        "event_type": event_type,
        "crowd_ratio": round(crowd_ratio, 3),
        "expected_crowd": expected_crowd,
        "venue_capacity": venue_capacity,
        "breakdown": {
            "base_score": base_score,
            "event_type_weight": event_weight,
            "no_permission_penalty": no_permission_penalty,
            "sop_penalty": sop_penalty,
            "missing_sops": missing_sops,
        },
        "final_score": final_score,
        "risk_level": risk_level,
        "auto_flag": auto_flag,
        "has_permission": has_permission,
        "emergency_contacts_count": len(emergency_contacts),
    }

    return result


def run_risk_analysis(event_data=None):
    """
    Run a full risk analysis and print formatted output.
    Can accept a dict or use defaults for demo.
    """
    if event_data is None:
        event_data = {
            "venue_name": "M. Chinnaswamy Stadium",
            "gps_lat": 12.9788,
            "gps_lon": 77.5999,
            "expected_crowd": 45000,
            "venue_capacity": 40000,
            "event_type": "sports",
            "has_permission": True,
            "emergency_contacts": ["Police: 100", "Ambulance: 108", "Fire: 101"],
            "barriers_setup": True,
            "medical_team_present": True,
            "exit_drill_done": False,
        }

    result = calculate_risk_score(**event_data)

    print_risk_banner(result["final_score"], result["risk_level"])

    if result["breakdown"]["missing_sops"]:
        print_sop_warning(result["breakdown"]["missing_sops"])

    return result


if __name__ == "__main__":
    from rich.console import Console
    from rich.table import Table

    console = Console()

    console.print("\n[bold cyan]=== CrowdSafe Pre-Event Risk Analysis ===[/bold cyan]\n")

    result = run_risk_analysis()

    console.print("\n[bold]Detailed Breakdown:[/bold]")
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Parameter")
    table.add_column("Value")

    table.add_row("Venue", result["venue_name"])
    table.add_row("GPS", f"{result['gps']['lat']}, {result['gps']['lon']}")
    table.add_row("Event Type", result["event_type"])
    table.add_row("Crowd Ratio", f"{result['crowd_ratio']:.3f}")
    table.add_row("Expected Crowd", f"{result['expected_crowd']:,}")
    table.add_row("Venue Capacity", f"{result['venue_capacity']:,}")
    table.add_row("Base Score", str(result["breakdown"]["base_score"]))
    table.add_row("Event Type Weight", f"+{result['breakdown']['event_type_weight']}")
    table.add_row("No Permission Penalty", f"+{result['breakdown']['no_permission_penalty']}")
    table.add_row("SOP Penalty", f"+{result['breakdown']['sop_penalty']}")
    table.add_row("Missing SOPs", ", ".join(result["breakdown"]["missing_sops"]) or "None")
    table.add_row("Final Score", f"[bold]{result['final_score']}/100[/bold]")
    table.add_row("Risk Level", f"[bold]{result['risk_level']}[/bold]")
    table.add_row("Auto-Flagged", "Yes" if result["auto_flag"] else "No")

    console.print(table)
