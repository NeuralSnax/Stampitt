"""
CrowdSafe Engine - Post-Incident Analytics & Report Generator
Generates comprehensive post-incident reports with timeline replay and PDF export.
"""

import json
import os
import time
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from crowdsafe.utils.mock_data import generate_mock_incidents, generate_zone_configs, generate_mock_density_log
from crowdsafe.utils.pdf_exporter import export_incident_report_pdf, export_city_stats_pdf

console = Console()


def build_density_table(density_log):
    """Build a rich Table from density log entries."""
    table = Table(title="Crowd Density Log", show_header=True, header_style="bold cyan")
    table.add_column("Time")
    table.add_column("Tick")
    table.add_column("Zone")
    table.add_column("People", justify="right")
    table.add_column("Density", justify="right")
    table.add_column("Status")

    status_colors = {
        "SAFE": "green",
        "COMFORTABLE": "green",
        "CAUTION": "yellow",
        "WARNING": "red",
        "CRITICAL": "bold red",
    }

    for entry in density_log:
        ts = entry.get("timestamp", "")
        tick = entry.get("tick", 0)
        for zone in entry.get("zones", []):
            density = zone.get("density", 0)
            if density < 2:
                status = "SAFE"
            elif density < 4:
                status = "COMFORTABLE"
            elif density < 5:
                status = "CAUTION"
            elif density < 7:
                status = "WARNING"
            else:
                status = "CRITICAL"

            color = status_colors.get(status, "white")
            table.add_row(
                ts,
                str(tick),
                zone.get("zone_id", ""),
                str(zone.get("people", 0)),
                f"{density:.2f}",
                f"[{color}]{status}[/{color}]",
            )

    return table


def extract_critical_timeline(density_log):
    """Extract timeline of events when thresholds were crossed."""
    timeline = []
    for entry in density_log:
        ts = entry.get("timestamp", "")
        for zone in entry.get("zones", []):
            density = zone.get("density", 0)
            if density >= 5:
                status = "CRITICAL" if density >= 7 else "WARNING"
                timeline.append(
                    {
                        "timestamp": ts,
                        "zone": zone.get("zone_id", ""),
                        "density": density,
                        "status": status,
                        "people": zone.get("people", 0),
                    }
                )
    return timeline


def run_timeline_replay(density_log, delay=0.3):
    """Print each log entry with delay to simulate playback."""
    console.print("\n[bold cyan]=== Timeline Replay ===[/bold cyan]\n")
    console.print("[dim]Playing back density readings...[/dim]\n")

    for entry in density_log:
        ts = entry.get("timestamp", "")
        tick = entry.get("tick", 0)
        console.print(f"[bold blue]--- Tick {tick} | {ts} ---[/bold blue]")

        for zone in entry.get("zones", []):
            density = zone.get("density", 0)
            if density >= 7:
                color = "bold red"
                marker = "[!!!]"
            elif density >= 5:
                color = "red"
                marker = "[!!]"
            elif density >= 4:
                color = "yellow"
                marker = "[!]"
            else:
                color = "green"
                marker = "[ok]"

            console.print(
                f"  [{color}]{marker} {zone.get('zone_id', '')}: "
                f"{zone.get('people', 0)} people, "
                f"density={density:.2f}[/{color}]"
            )

        console.print("")
        time.sleep(delay)


def generate_report(density_log=None, audit_trail=None, event_info=None, incidents=None):
    """
    Generate a comprehensive post-incident report.

    Args:
        density_log: List of density readings from crowd_density.py
        audit_trail: List of audit entries from permit_checker.py
        event_info: Dict of event information
        incidents: List of historical incidents

    Returns:
        Report dict suitable for PDF export.
    """
    if density_log is None:
        zones = generate_zone_configs()
        density_log = generate_mock_density_log(zones, ticks=8)

    if audit_trail is None:
        audit_trail = [
            {"role": "SYSTEM", "action": "AUTO_CHECK_PASS", "timestamp": "2026-04-05 17:00:00", "remarks": "Auto-check passed"},
            {"role": "POLICE", "action": "APPROVED", "timestamp": "2026-04-05 17:30:00", "remarks": "Cleared"},
            {"role": "GOVERNMENT", "action": "FINAL_APPROVED", "timestamp": "2026-04-05 18:00:00", "remarks": "Approved"},
        ]

    if event_info is None:
        event_info = {
            "Event": "RCB vs MI - IPL Match",
            "Venue": "M. Chinnaswamy Stadium",
            "Date": "2026-04-05",
            "Expected Crowd": "45,000",
            "Capacity": "40,000",
        }

    if incidents is None:
        incidents = generate_mock_incidents()

    critical_timeline = extract_critical_timeline(density_log)

    max_density = 0
    for entry in density_log:
        for zone in entry.get("zones", []):
            if zone.get("density", 0) > max_density:
                max_density = zone["density"]

    if max_density >= 7:
        risk_level = "CRITICAL"
        risk_score = 95
    elif max_density >= 5:
        risk_level = "HIGH"
        risk_score = 75
    elif max_density >= 4:
        risk_level = "MEDIUM"
        risk_score = 55
    else:
        risk_level = "LOW"
        risk_score = 30

    summary_parts = [
        f"Post-incident analysis for {event_info.get('Event', 'Unknown Event')}.",
        f"Maximum recorded density: {max_density:.2f} people/sqm ({risk_level} risk level).",
        f"Critical threshold crossings: {len(critical_timeline)}.",
        f"Total density readings logged: {sum(len(e.get('zones', [])) for e in density_log)}.",
    ]

    if critical_timeline:
        worst = max(critical_timeline, key=lambda x: x["density"])
        summary_parts.append(
            f"Peak incident: {worst['zone']} at {worst['timestamp']} with density {worst['density']:.2f}."
        )

    summary = " ".join(summary_parts)

    report = {
        "event_info": event_info,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "density_log": density_log,
        "critical_timeline": critical_timeline,
        "audit_trail": audit_trail,
        "incidents": incidents,
        "summary": summary,
    }

    return report


def print_report(report):
    """Print a formatted report to the terminal."""
    console.print("\n[bold cyan]=== CrowdSafe Post-Incident Report ===[/bold cyan]\n")

    event_info = report.get("event_info", {})
    info_table = Table(title="Event Information", show_header=True, header_style="bold cyan")
    info_table.add_column("Field")
    info_table.add_column("Value")
    for k, v in event_info.items():
        info_table.add_row(k, str(v))
    console.print(info_table)

    console.print(f"\n[bold]Risk Score:[/bold] {report.get('risk_score', 'N/A')}/100")
    console.print(f"[bold]Risk Level:[/bold] {report.get('risk_level', 'N/A')}")

    density_log = report.get("density_log", [])
    if density_log:
        console.print(build_density_table(density_log))

    critical_timeline = report.get("critical_timeline", [])
    if critical_timeline:
        console.print("\n[bold red]Critical Events Timeline:[/bold red]")
        tl_table = Table(show_header=True, header_style="bold red")
        tl_table.add_column("Time")
        tl_table.add_column("Zone")
        tl_table.add_column("Density", justify="right")
        tl_table.add_column("Status")
        tl_table.add_column("People", justify="right")
        for evt in critical_timeline:
            color = "bold red" if evt["status"] == "CRITICAL" else "red"
            tl_table.add_row(
                evt["timestamp"],
                evt["zone"],
                f"{evt['density']:.2f}",
                f"[{color}]{evt['status']}[/{color}]",
                str(evt["people"]),
            )
        console.print(tl_table)

    audit_trail = report.get("audit_trail", [])
    if audit_trail:
        console.print("\n[bold]Audit Trail:[/bold]")
        at_table = Table(show_header=True, header_style="bold cyan")
        at_table.add_column("Role")
        at_table.add_column("Action")
        at_table.add_column("Time")
        at_table.add_column("Remarks")
        for entry in audit_trail:
            at_table.add_row(
                entry.get("role", ""),
                entry.get("action", ""),
                entry.get("timestamp", ""),
                entry.get("remarks", ""),
            )
        console.print(at_table)

    console.print(f"\n[bold]Summary:[/bold] {report.get('summary', '')}")

    return report


def export_report_to_pdf(report, output_path=None):
    """Export the report to PDF and return the file path."""
    path = export_incident_report_pdf(report, output_path)
    console.print(f"\n[bold green]PDF exported to: {path}[/bold green]")
    return path


def compute_city_stats(incidents=None):
    """Compute anonymized city-wide statistics from incident data."""
    if incidents is None:
        incidents = generate_mock_incidents()

    total = len(incidents)
    total_injuries = sum(i.get("injuries", 0) for i in incidents)
    total_deaths = sum(i.get("deaths", 0) for i in incidents)
    avg_response = sum(i.get("response_time_minutes", 0) for i in incidents) / max(total, 1)

    event_type_risks = {}
    for inc in incidents:
        etype = inc.get("event_type", "unknown")
        if etype not in event_type_risks:
            event_type_risks[etype] = {"total_risk": 0, "count": 0}
        event_type_risks[etype]["total_risk"] += inc.get("risk_score", 0)
        event_type_risks[etype]["count"] += 1

    for etype in event_type_risks:
        data = event_type_risks[etype]
        data["avg_risk"] = data["total_risk"] / max(data["count"], 1)

    peak_hours = {}
    for inc in incidents:
        date_str = inc.get("date", "")
        if date_str:
            try:
                hour = datetime.strptime(date_str, "%Y-%m-%d").hour
                peak_hours[hour] = peak_hours.get(hour, 0) + 1
            except ValueError:
                pass

    if not peak_hours:
        peak_hours = {19: 2, 16: 1, 10: 1, 23: 1}

    stats = {
        "total_incidents": total,
        "total_injuries": total_injuries,
        "total_deaths": total_deaths,
        "avg_response_time": avg_response,
        "event_type_risks": event_type_risks,
        "peak_hours": peak_hours,
    }

    return stats


def print_city_stats(stats):
    """Print city-wide statistics summary."""
    console.print("\n[bold cyan]=== City-Wide Safety Statistics ===[/bold cyan]\n")
    console.print(f"[bold]Total Incidents:[/bold] {stats['total_incidents']}")
    console.print(f"[bold]Total Injuries:[/bold] {stats['total_injuries']}")
    console.print(f"[bold]Total Fatalities:[/bold] {stats['total_deaths']}")
    console.print(f"[bold]Avg Response Time:[/bold] {stats['avg_response_time']:.1f} minutes")

    console.print("\n[bold]Risk by Event Type:[/bold]")
    risk_table = Table(show_header=True, header_style="bold cyan")
    risk_table.add_column("Event Type")
    risk_table.add_column("Avg Risk Score", justify="right")
    risk_table.add_column("Incidents", justify="right")
    for etype, data in sorted(stats["event_type_risks"].items(), key=lambda x: x[1]["avg_risk"], reverse=True):
        risk_table.add_row(etype, f"{data['avg_risk']:.1f}", str(data["count"]))
    console.print(risk_table)

    console.print("\n[bold]Peak Incident Hours:[/bold]")
    for hour, count in sorted(stats["peak_hours"].items(), key=lambda x: x[1], reverse=True):
        bar = "#" * count
        console.print(f"  {hour:02d}:00 - {bar} ({count})")

    most_dangerous = max(stats["event_type_risks"].items(), key=lambda x: x[1]["avg_risk"])
    console.print(f"\n[bold red]Most Dangerous Event Type: {most_dangerous[0]} (avg risk: {most_dangerous[1]['avg_risk']:.1f})[/bold red]")


def run_incident_reporter(density_log=None, audit_trail=None, event_info=None, incidents=None, export_pdf=True, replay=False):
    """
    Main entry point for post-incident reporting.

    Args:
        density_log: Optional density log data
        audit_trail: Optional audit trail data
        event_info: Optional event info
        incidents: Optional incident data
        export_pdf: Whether to export to PDF
        replay: Whether to run timeline replay

    Returns:
        Report dict
    """
    report = generate_report(density_log, audit_trail, event_info, incidents)
    print_report(report)

    if replay:
        run_timeline_replay(report["density_log"])

    if export_pdf:
        export_report_to_pdf(report)

    stats = compute_city_stats(incidents)
    print_city_stats(stats)

    return report


if __name__ == "__main__":
    run_incident_reporter(replay=True, export_pdf=True)
