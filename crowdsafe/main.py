"""
CrowdSafe Engine v1.0 -- Main Entry Point
Interactive CLI menu for crowd safety analytics system.
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, IntPrompt, Confirm, FloatPrompt
from rich.table import Table

from crowdsafe.utils.mock_data import (
    generate_mock_events,
    generate_mock_incidents,
    generate_zone_configs,
    generate_mock_density_log,
)

console = Console(force_terminal=True, legacy_windows=False, color_system="truecolor")


def print_banner():
    banner = Panel(
        Text(
            "  CROWDSAFE ENGINE v1.0\n"
            "  Crowd Safety Analytics\n"
            "  Inspired by real stampede incidents",
            style="bold cyan",
            justify="center",
        ),
        border_style="cyan",
    )
    console.print(banner)


def print_menu():
    console.print("\n[bold]What would you like to do?[/bold]\n")
    console.print("  [bold cyan]1.[/bold cyan] Pre-Event Risk Analysis")
    console.print("     [dim]Score an event's crowd safety risk before it happens[/dim]")
    console.print("  [bold cyan]2.[/bold cyan] Live Crowd Density Monitor")
    console.print("     [dim]Simulate real-time crowd density across venue zones[/dim]")
    console.print("  [bold cyan]3.[/bold cyan] Social Media Surge Analysis")
    console.print("     [dim]Detect viral posts that could trigger dangerous crowd surges[/dim]")
    console.print("  [bold cyan]4.[/bold cyan] Permit Compliance Checker")
    console.print("     [dim]Run multi-role permit approval with auto-rejection rules[/dim]")
    console.print("  [bold cyan]5.[/bold cyan] Post-Incident Report & PDF")
    console.print("     [dim]Generate full incident report with timeline replay and PDF export[/dim]")
    console.print("  [bold cyan]6.[/bold cyan] Rare Problem Solver Panel")
    console.print("     [dim]Gate balancing, crowd rebound, emergency corridors, broadcasts[/dim]")
    console.print("  [bold magenta]7.[/bold magenta] CCTV Live Monitoring (YOLO)")
    console.print("     [dim]Background YOLO detection on camera feeds -- auto-alerts + PDF[/dim]")
    console.print("  [bold red]8.[/bold red] Exit\n")


def option_1_risk_analysis():
    """Run pre-event risk analysis with customization."""
    from crowdsafe.models.risk_engine import calculate_risk_score
    from crowdsafe.utils.alerts import print_risk_banner, print_sop_warning

    console.print("\n[bold cyan]=== Pre-Event Risk Analysis ===[/bold cyan]\n")
    console.print("[dim]Evaluates crowd safety risk based on venue capacity, crowd size,[/dim]")
    console.print("[dim]event type, permissions, and safety preparations (SOPs).[/dim]\n")

    console.print("  [bold]1.[/bold] Use sample event data (quick demo)")
    console.print("  [bold]2.[/bold] Enter custom event details")
    console.print("  [bold]3.[/bold] Compare multiple events side-by-side\n")

    mode = IntPrompt.ask("Select mode", default=1)

    if mode == 1:
        events = generate_mock_events()
        console.print("\n[bold]Available Sample Events:[/bold]\n")
        for i, evt in enumerate(events, 1):
            ratio = evt["expected_crowd"] / evt["venue_capacity"]
            perm = "[green]Yes[/green]" if evt.get("has_permission") else "[red]No[/red]"
            console.print(f"  {i}. {evt['venue_name']}")
            console.print(f"     Type: {evt['event_type']} | Crowd: {evt['expected_crowd']:,}/{evt['venue_capacity']:,} (ratio: {ratio:.2f}) | Permission: {perm}")
        console.print("")

        choice = IntPrompt.ask("Select event number", default=1)
        idx = min(max(choice - 1, 0), len(events) - 1)
        event = events[idx]

    elif mode == 2:
        console.print("\n[bold]Enter Custom Event Details:[/bold]\n")
        console.print("[dim]Tip: Higher crowd ratio and missing SOPs = higher risk[/dim]\n")
        event = {
            "venue_name": Prompt.ask("Venue name", default="Custom Venue"),
            "gps_lat": float(Prompt.ask("GPS Latitude", default="12.9788")),
            "gps_lon": float(Prompt.ask("GPS Longitude", default="77.5999")),
            "expected_crowd": int(Prompt.ask("Expected crowd size", default="30000")),
            "venue_capacity": int(Prompt.ask("Venue max capacity", default="25000")),
            "event_type": Prompt.ask(
                "Event type",
                choices=["concert", "sports", "religious", "political", "spontaneous"],
                default="concert",
            ),
            "has_permission": Confirm.ask("Has official government permission?", default=True),
            "emergency_contacts": ["Police: 100", "Ambulance: 108"],
            "barriers_setup": Confirm.ask("Physical barriers set up?", default=True),
            "medical_team_present": Confirm.ask("Medical team on standby?", default=True),
            "exit_drill_done": Confirm.ask("Emergency exit drill conducted?", default=False),
        }

    elif mode == 3:
        events = generate_mock_events()
        results = []
        console.print("\n[bold]Comparing All Sample Events:[/bold]\n")
        for evt in events:
            risk_params = _extract_risk_params(evt)
            result = calculate_risk_score(**risk_params)
            results.append(result)
            color = {"LOW": "green", "MEDIUM": "yellow", "HIGH": "red", "CRITICAL": "bold red"}.get(result["risk_level"], "white")
            console.print(f"  [{color}]{result['venue_name']}[/{color}]")
            console.print(f"     Score: {result['final_score']}/100 | Level: [{color}]{result['risk_level']}[/{color}] | Ratio: {result['crowd_ratio']:.2f}\n")

        comp_table = Table(title="Risk Comparison Table", show_header=True, header_style="bold cyan")
        comp_table.add_column("Venue")
        comp_table.add_column("Type")
        comp_table.add_column("Crowd Ratio", justify="right")
        comp_table.add_column("Base Score", justify="right")
        comp_table.add_column("Penalties", justify="right")
        comp_table.add_column("Final Score", justify="right")
        comp_table.add_column("Risk Level")
        for r in results:
            color = {"LOW": "green", "MEDIUM": "yellow", "HIGH": "red", "CRITICAL": "bold red"}.get(r["risk_level"], "white")
            penalties = r["breakdown"]["no_permission_penalty"] + r["breakdown"]["sop_penalty"]
            comp_table.add_row(
                r["venue_name"],
                r["event_type"],
                f"{r['crowd_ratio']:.2f}",
                str(r["breakdown"]["base_score"]),
                f"+{penalties}",
                f"[bold]{r['final_score']}[/bold]",
                f"[{color}]{r['risk_level']}[/{color}]",
            )
        console.print(comp_table)
        return

    risk_params = _extract_risk_params(event)
    result = calculate_risk_score(**risk_params)

    print_risk_banner(result["final_score"], result["risk_level"])

    if result["breakdown"]["missing_sops"]:
        print_sop_warning(result["breakdown"]["missing_sops"])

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
    table.add_row("Base Score (from crowd ratio)", str(result["breakdown"]["base_score"]))
    table.add_row("Event Type Weight", f"+{result['breakdown']['event_type_weight']}")
    table.add_row("No Permission Penalty", f"+{result['breakdown']['no_permission_penalty']}")
    table.add_row("SOP Penalty (+5 per missing item)", f"+{result['breakdown']['sop_penalty']}")
    table.add_row("Missing SOPs", ", ".join(result["breakdown"]["missing_sops"]) or "None (all complete)")
    table.add_row("Final Score", f"[bold]{result['final_score']}/100[/bold]")
    table.add_row("Risk Level", f"[bold]{result['risk_level']}[/bold]")
    table.add_row("Auto-Flagged", "[red]Yes -- requires immediate attention[/red]" if result["auto_flag"] else "[green]No[/green]")

    console.print(table)


def _extract_risk_params(event):
    return {k: v for k, v in event.items() if k in [
        "venue_name", "gps_lat", "gps_lon", "expected_crowd", "venue_capacity",
        "event_type", "has_permission", "emergency_contacts",
        "barriers_setup", "medical_team_present", "exit_drill_done",
    ]}


def option_2_crowd_density():
    """Run live crowd density monitor with full customization."""
    from crowdsafe.models.crowd_density import run_density_monitor, simulate_density_tick, build_dashboard_table
    import copy
    from datetime import datetime

    console.print("\n[bold cyan]=== Live Crowd Density Monitor ===[/bold cyan]\n")
    console.print("[dim]Simulates crowd density readings across venue zones in real-time.[/dim]")
    console.print("[dim]Each zone shows people count, density (people/sqm), and safety status.[/dim]\n")

    console.print("  [bold]1.[/bold] Quick demo (default settings)")
    console.print("  [bold]2.[/bold] Custom simulation (adjust parameters)")
    console.print("  [bold]3.[/bold] Stress test (high crowd scenario)\n")

    mode = IntPrompt.ask("Select mode", default=1)

    if mode == 1:
        log = run_density_monitor(duration_ticks=5, tick_interval=1)

    elif mode == 2:
        console.print("\n[bold]Customize Simulation Parameters:[/bold]\n")
        console.print("[dim]Density thresholds: <2 SAFE | 2-4 COMFORTABLE | 4-5 CAUTION | 5-7 WARNING | 7+ CRITICAL[/dim]\n")

        ticks = IntPrompt.ask("Number of simulation ticks (time steps)", default=8, show_default=True)
        interval = IntPrompt.ask("Seconds between each tick", default=1, show_default=True)
        variance = IntPrompt.ask("Crowd variance per tick (how much crowd changes)", default=200, show_default=True)

        console.print("\n  [bold]1.[/bold] Default zones (stadium: gates, field, stands, parking)")
        console.print("  [bold]2.[/bold] Small venue (conference hall)")
        console.print("  [bold]3.[/bold] Open ground (festival)\n")

        zone_choice = IntPrompt.ask("Select zone layout", default=1)

        if zone_choice == 1:
            zones = generate_zone_configs()
        elif zone_choice == 2:
            zones = [
                {"zone_id": "LOBBY", "name": "Main Lobby", "area_sqm": 300, "current_people_count": 200},
                {"zone_id": "HALL_A", "name": "Hall A", "area_sqm": 500, "current_people_count": 400},
                {"zone_id": "HALL_B", "name": "Hall B", "area_sqm": 400, "current_people_count": 350},
                {"zone_id": "CORRIDOR", "name": "Main Corridor", "area_sqm": 150, "current_people_count": 100},
                {"zone_id": "EXIT_N", "name": "North Exit", "area_sqm": 100, "current_people_count": 50},
                {"zone_id": "EXIT_S", "name": "South Exit", "area_sqm": 100, "current_people_count": 30},
            ]
        else:
            zones = [
                {"zone_id": "MAIN_STAGE", "name": "Main Stage Area", "area_sqm": 2000, "current_people_count": 8000},
                {"zone_id": "FOOD_AREA", "name": "Food Court", "area_sqm": 800, "current_people_count": 2500},
                {"zone_id": "ENTRY_GATE", "name": "Entry Gate", "area_sqm": 400, "current_people_count": 1500},
                {"zone_id": "VIP_ZONE", "name": "VIP Section", "area_sqm": 500, "current_people_count": 300},
                {"zone_id": "GENERAL", "name": "General Area", "area_sqm": 3000, "current_people_count": 10000},
                {"zone_id": "PARKING", "name": "Parking Area", "area_sqm": 5000, "current_people_count": 2000},
            ]

        console.print(f"\n[dim]Starting simulation: {ticks} ticks, {interval}s interval, +/-{variance} variance[/dim]\n")
        log = run_density_monitor(duration_ticks=ticks, tick_interval=interval, zones=zones)

    elif mode == 3:
        console.print("\n[bold red]STRESS TEST MODE[/bold red]")
        console.print("[dim]Simulates a dangerous overcrowding scenario with high initial density.[/dim]\n")
        zones = [
            {"zone_id": "GATE_A", "name": "Gate A - Bottleneck", "area_sqm": 200, "current_people_count": 1400},
            {"zone_id": "GATE_B", "name": "Gate B - Narrow", "area_sqm": 150, "current_people_count": 1100},
            {"zone_id": "FIELD", "name": "Main Field", "area_sqm": 3000, "current_people_count": 25000},
            {"zone_id": "STANDS", "name": "Stands", "area_sqm": 1500, "current_people_count": 12000},
            {"zone_id": "CORRIDOR", "name": "Exit Corridor", "area_sqm": 100, "current_people_count": 800},
        ]
        console.print("[dim]Running 10 ticks with high crowd pressure...[/dim]\n")
        log = run_density_monitor(duration_ticks=10, tick_interval=1, zones=zones)

    console.print("\n[bold]Critical Events Summary:[/bold]")
    critical_count = 0
    warning_count = 0
    for entry in log:
        for z in entry["zones"]:
            if z["status"] == "CRITICAL":
                console.print(f"  [bold red]{entry['timestamp']} - {z['name']}: {z['density']:.2f} ({z['status']})[/bold red]")
                critical_count += 1
            elif z["status"] == "WARNING":
                console.print(f"  [red]{entry['timestamp']} - {z['name']}: {z['density']:.2f} ({z['status']})[/red]")
                warning_count += 1
    if critical_count == 0 and warning_count == 0:
        console.print("  [green]No critical or warning events detected. All zones remained safe.[/green]")
    else:
        console.print(f"\n  [dim]Total: {critical_count} critical, {warning_count} warnings[/dim]")


def option_3_social_surge():
    """Run social media surge analysis with customization."""
    from crowdsafe.models.social_surge import run_social_surge_analysis, calculate_virality, estimate_crowd_surge, detect_fake_posts, analyze_post
    from crowdsafe.utils.mock_data import generate_mock_social_posts

    console.print("\n[bold cyan]=== Social Media Surge Analysis ===[/bold cyan]\n")
    console.print("[dim]Analyzes social media posts to predict crowd surges from viral content.[/dim]")
    console.print("[dim]Detects fake posts, celebrity amplification, and estimates additional crowd.[/dim]\n")

    console.print("  [bold]1.[/bold] Analyze sample social media feed")
    console.print("  [bold]2.[/bold] Create and analyze a custom post")
    console.print("  [bold]3.[/bold] Simulate real-time feed (with delays)\n")

    mode = IntPrompt.ask("Select mode", default=1)

    if mode == 1:
        console.print("\n[dim]Processing 8 sample posts from Twitter, Instagram, Facebook, WhatsApp...[/dim]\n")
        run_social_surge_analysis(simulate_realtime=False)

    elif mode == 2:
        console.print("\n[bold]Create a Custom Social Media Post:[/bold]\n")
        console.print("[dim]Enter post details to calculate its virality and crowd surge risk.[/dim]\n")

        platform = Prompt.ask("Platform", choices=["Twitter", "Instagram", "Facebook", "WhatsApp", "YouTube"], default="Twitter")
        username = Prompt.ask("Username (e.g., @handle)", default="@event_organizer")
        text = Prompt.ask("Post text", default="Huge event tonight! Everyone come!")
        reach = int(Prompt.ask("Estimated reach (number of people who see this)", default="500000"))
        retweets = int(Prompt.ask("Retweet/share count", default="5000"))
        likes = int(Prompt.ask("Like count", default="20000"))
        is_celebrity = Confirm.ask("Posted by a celebrity/influencer?", default=False)
        is_verified = Confirm.ask("Account is verified?", default=True)
        claimed_organizer = Confirm.ask("Claims to be official event organizer?", default=False)

        custom_post = {
            "post_id": "CUSTOM01",
            "platform": platform,
            "username": username,
            "display_name": username,
            "text": text,
            "hashtags": ["#Event"],
            "reach": reach,
            "retweet_count": retweets,
            "likes": likes,
            "timestamp": "2026-04-05T18:00:00",
            "is_celebrity": is_celebrity,
            "is_verified": is_verified,
            "linked_event": "CUSTOM",
            "claimed_organizer": claimed_organizer,
        }

        analysis = analyze_post(custom_post)

        console.print(f"\n[bold]Post Analysis:[/bold]")
        console.print(f"  Platform: {analysis['platform']} | User: {analysis['username']}")
        console.print(f"  Reach: {analysis['reach']:,}")
        console.print(f"  Engagement Rate: {analysis['engagement_rate']}%")
        console.print(f"  Virality Score: [bold]{analysis['virality']:.1f}/100[/bold]")

        if analysis["estimated_surge"] > 0:
            console.print(f"  Estimated Crowd Surge: [bold red]+{analysis['estimated_surge']:,} people[/bold red]")
        else:
            console.print(f"  Estimated Crowd Surge: [green]Negligible[/green]")

        if analysis["is_fake"]:
            console.print(f"  [bold red]FAKE POST DETECTED: Unverified account claiming to be organizer![/bold red]")

    elif mode == 3:
        console.print("\n[dim]Simulating real-time social media feed with delays...[/dim]\n")
        run_social_surge_analysis(simulate_realtime=True)


def option_4_permit_check():
    """Run permit compliance check with customization."""
    from crowdsafe.models.permit_checker import PermitChecker

    console.print("\n[bold cyan]=== Permit Compliance Checker ===[/bold cyan]\n")
    console.print("[dim]Multi-role permit approval workflow with automatic rejection rules.[/dim]")
    console.print("[dim]Auto-rejects if: crowd ratio > 0.9, no permission, or no emergency contacts.[/dim]\n")

    console.print("  [bold]1.[/bold] Use sample event")
    console.print("  [bold]2.[/bold] Enter custom event details")
    console.print("  [bold]3.[/bold] Test auto-rejection scenarios\n")

    mode = IntPrompt.ask("Select mode", default=1)

    if mode == 1:
        events = generate_mock_events()
        console.print("\n[bold]Available Events:[/bold]\n")
        for i, evt in enumerate(events, 1):
            ratio = evt["expected_crowd"] / evt["venue_capacity"]
            perm = "[green]Yes[/green]" if evt.get("has_permission") else "[red]No[/red]"
            contacts = len(evt.get("emergency_contacts", []))
            console.print(f"  {i}. {evt['venue_name']} ({evt['event_type']})")
            console.print(f"     Ratio: {ratio:.2f} | Permission: {perm} | Emergency Contacts: {contacts}")
        console.print("")

        choice = IntPrompt.ask("Select event number", default=1)
        idx = min(max(choice - 1, 0), len(events) - 1)
        event = events[idx]

    elif mode == 2:
        console.print("\n[bold]Enter Permit Details:[/bold]\n")
        event = {
            "venue_name": Prompt.ask("Venue name", default="Custom Venue"),
            "expected_crowd": int(Prompt.ask("Expected crowd", default="20000")),
            "venue_capacity": int(Prompt.ask("Venue capacity", default="15000")),
            "has_permission": Confirm.ask("Has official permission?", default=True),
            "emergency_contacts": ["Police: 100", "Ambulance: 108"],
        }

    elif mode == 3:
        console.print("\n[bold]Auto-Rejection Test Scenarios:[/bold]\n")
        scenarios = [
            {
                "name": "Overcrowded Event",
                "data": {"venue_name": "Small Hall", "expected_crowd": 5000, "venue_capacity": 1000, "has_permission": True, "emergency_contacts": ["100"]},
                "expect": "Crowd ratio 5.0 > 0.9 threshold",
            },
            {
                "name": "No Permission",
                "data": {"venue_name": "Open Ground", "expected_crowd": 5000, "venue_capacity": 10000, "has_permission": False, "emergency_contacts": ["100"]},
                "expect": "No official permission",
            },
            {
                "name": "No Emergency Contacts",
                "data": {"venue_name": "Community Center", "expected_crowd": 5000, "venue_capacity": 10000, "has_permission": True, "emergency_contacts": []},
                "expect": "No emergency contacts provided",
            },
            {
                "name": "Valid Event (Should Pass)",
                "data": {"venue_name": "Convention Center", "expected_crowd": 5000, "venue_capacity": 10000, "has_permission": True, "emergency_contacts": ["100", "108"]},
                "expect": "Passes all checks",
            },
        ]

        for i, sc in enumerate(scenarios, 1):
            console.print(f"  {i}. {sc['name']}")
            console.print(f"     Expected: {sc['expect']}")

        console.print("")
        sc_choice = IntPrompt.ask("Select scenario to test", default=1)
        idx = min(max(sc_choice - 1, 0), len(scenarios) - 1)
        event = scenarios[idx]["data"]
        console.print(f"\n[dim]Testing: {scenarios[idx]['name']}[/dim]\n")

    checker = PermitChecker(event)

    ratio = event.get("expected_crowd", 0) / max(event.get("venue_capacity", 1), 1)
    console.print(f"[bold]Event:[/bold] {event.get('venue_name', 'Unknown')}")
    console.print(f"[bold]Expected Crowd:[/bold] {event.get('expected_crowd', 0):,}")
    console.print(f"[bold]Venue Capacity:[/bold] {event.get('venue_capacity', 0):,}")
    console.print(f"[bold]Crowd Ratio:[/bold] {ratio:.2f}")
    console.print(f"[bold]Has Permission:[/bold] {'Yes' if event.get('has_permission') else 'No'}")
    console.print(f"[bold]Emergency Contacts:[/bold] {len(event.get('emergency_contacts', []))}\n")

    console.print("[bold]Step 1: Automatic Compliance Check[/bold]")
    passed = checker.auto_check()

    if not passed:
        console.print(f"[bold red]AUTO-REJECTED:[/bold red] {checker.rejection_reason}")
        checker.print_audit_trail()
        return

    console.print("[bold green]Auto-check passed. Status: PENDING_APPROVAL[/bold green]")

    console.print("\n[bold]Step 2: Police Review[/bold]")
    police_approve = Confirm.ask("Police approve?", default=True)
    remarks = Prompt.ask("Police remarks", default="Cleared after site inspection" if police_approve else "Safety concerns identified")
    checker.police_review(approve=police_approve, remarks=remarks)
    console.print(f"[bold]Police Status:[/bold] {checker.status}")

    if checker.status == "REJECTED":
        checker.print_audit_trail()
        return

    console.print("\n[bold]Step 3: Government Final Review[/bold]")
    gov_approve = Confirm.ask("Government approve?", default=True)
    gov_remarks = Prompt.ask("Government remarks", default="Final approval granted with standard conditions" if gov_approve else "Override rejection - safety concerns")
    checker.government_review(approve=gov_approve, remarks=gov_remarks)

    checker.print_status()
    checker.print_audit_trail()


def option_5_incident_report():
    """Generate post-incident report with customization."""
    from crowdsafe.models.incident_reporter import run_incident_reporter
    from crowdsafe.utils.mock_data import generate_mock_density_log, generate_zone_configs

    console.print("\n[bold cyan]=== Post-Incident Report Generator ===[/bold cyan]\n")
    console.print("[dim]Generates a comprehensive report including:[/dim]")
    console.print("[dim]- Timestamped crowd density log[/dim]")
    console.print("[dim]- Critical events timeline[/dim]")
    console.print("[dim]- Audit trail of approvals[/dim]")
    console.print("[dim]- City-wide safety statistics[/dim]\n")

    console.print("  [bold]1.[/bold] Standard report (default settings)")
    console.print("  [bold]2.[/bold] Custom report (adjust parameters)")
    console.print("  [bold]3.[/bold] Quick summary only (no replay, no PDF)\n")

    mode = IntPrompt.ask("Select mode", default=1)

    if mode == 1:
        zones = generate_zone_configs()
        density_log = generate_mock_density_log(zones, ticks=8)
        replay = Confirm.ask("Run timeline replay (animated playback)?", default=True)
        export_pdf = Confirm.ask("Export report to PDF?", default=True)

    elif mode == 2:
        console.print("\n[bold]Customize Report:[/bold]\n")
        ticks = IntPrompt.ask("Number of density log entries (time steps)", default=10, show_default=True)
        replay = Confirm.ask("Run timeline replay?", default=True)
        export_pdf = Confirm.ask("Export to PDF?", default=True)

        console.print("\n  [bold]1.[/bold] Stadium scenario")
        console.print("  [bold]2.[/bold] High-risk scenario (overcrowded)")
        console.print("  [bold]3.[/bold] Small venue scenario\n")

        scenario = IntPrompt.ask("Select scenario", default=1)
        zones = generate_zone_configs()
        if scenario == 2:
            for z in zones:
                z["current_people_count"] = int(z["current_people_count"] * 2.5)
        elif scenario == 3:
            zones = zones[:4]
            for z in zones:
                z["current_people_count"] = int(z["current_people_count"] * 0.5)

        density_log = generate_mock_density_log(zones, ticks=ticks)

    else:
        zones = generate_zone_configs()
        density_log = generate_mock_density_log(zones, ticks=4)
        replay = False
        export_pdf = False
        console.print("\n[dim]Generating quick summary...[/dim]\n")

    report = run_incident_reporter(
        density_log=density_log,
        replay=replay,
        export_pdf=export_pdf,
    )


def option_6_rare_solver():
    """Run rare problem solver panel with customization."""
    from crowdsafe.models.rare_solver import (
        gate_load_balancer,
        crowd_rebound_predictor,
        activate_protocol,
        find_emergency_corridor,
        broadcast_simulator,
    )

    console.print("\n[bold cyan]=== Rare Problem Solver Panel ===[/bold cyan]\n")
    console.print("[dim]Handles edge cases and spontaneous events that standard tools can't cover.[/dim]\n")

    console.print("  [bold]1.[/bold] Gate Load Balancer")
    console.print("     [dim]Find underused gates and redirect crowd from overloaded ones[/dim]")
    console.print("  [bold]2.[/bold] Crowd Rebound Predictor")
    console.print("     [dim]Predict if crowd will re-cluster after dispersal[/dim]")
    console.print("  [bold]3.[/bold] Spontaneous Celebration Protocol")
    console.print("     [dim]Activate emergency protocols for unplanned mass gatherings[/dim]")
    console.print("  [bold]4.[/bold] Medical Emergency Corridor")
    console.print("     [dim]Find shortest safe path from incident to ambulance exit (Dijkstra)[/dim]")
    console.print("  [bold]5.[/bold] Last-Minute Broadcast Simulator")
    console.print("     [dim]Simulate emergency alert delivery to attendees[/dim]")
    console.print("  [bold]6.[/bold] Run All Demonstrations")
    console.print("  [bold]0.[/bold] Back to Main Menu\n")

    choice = IntPrompt.ask("Select option", default=1)

    if choice == 1:
        console.print("\n[bold]Gate Load Balancer -- Analyze gate utilization and redistribute crowd.[/bold]\n")
        console.print("  [bold]1.[/bold] Default stadium gates")
        console.print("  [bold]2.[/bold] Custom gate configuration\n")

        gate_mode = IntPrompt.ask("Select", default=1)

        if gate_mode == 1:
            gates = [
                {"gate_id": "G1", "name": "Gate A - Main", "capacity": 5000, "current_load": 4800},
                {"gate_id": "G2", "name": "Gate B - VIP", "capacity": 2000, "current_load": 1900},
                {"gate_id": "G3", "name": "Gate C - General", "capacity": 4000, "current_load": 1200},
                {"gate_id": "G4", "name": "Gate D - Emergency", "capacity": 3000, "current_load": 500},
                {"gate_id": "G5", "name": "Gate E - Staff", "capacity": 1500, "current_load": 200},
            ]
        else:
            console.print("\n[bold]Enter Gate Details (enter empty gate name to finish):[/bold]\n")
            gates = []
            gid = 1
            while True:
                name = Prompt.ask(f"Gate {gid} name (or empty to finish)", default="")
                if not name:
                    break
                cap = int(Prompt.ask(f"  Capacity", default="3000"))
                load = int(Prompt.ask(f"  Current load", default="1500"))
                gates.append({"gate_id": f"G{gid}", "name": name, "capacity": cap, "current_load": load})
                gid += 1

        if gates:
            gate_load_balancer(gates)
        else:
            console.print("[yellow]No gates provided.[/yellow]")

    elif choice == 2:
        console.print("\n[bold]Crowd Rebound Predictor -- Will the crowd re-cluster after dispersing?[/bold]\n")
        console.print("[dim]Uses exponential decay model with random noise to predict density over time.[/dim]\n")

        initial = float(Prompt.ask("Initial density after event (people/sqm)", default="6.5"))
        decay = float(Prompt.ask("Decay rate per minute (higher = faster dispersal)", default="0.08"))
        noise = float(Prompt.ask("Noise std deviation (randomness factor)", default="0.3"))

        console.print("\n  [bold]1.[/bold] Standard prediction (5, 10, 15, 30 min)")
        console.print("  [bold]2.[/bold] Custom time points\n")

        time_mode = IntPrompt.ask("Select", default=1)
        if time_mode == 1:
            time_points = [5, 10, 15, 30]
        else:
            console.print("[dim]Enter time points in minutes, separated by commas[/dim]")
            raw = Prompt.ask("Time points", default="5, 10, 15, 20, 30, 45, 60")
            time_points = [int(x.strip()) for x in raw.split(",") if x.strip().isdigit()]

        crowd_rebound_predictor(initial_density=initial, decay_rate=decay, noise_std=noise, time_points=time_points)

    elif choice == 3:
        console.print("\n[bold]Spontaneous Celebration Protocol -- Activate emergency response for unplanned gatherings.[/bold]\n")
        console.print("  [bold]1.[/bold] Sports Victory Night (e.g., IPL win celebration)")
        console.print("  [bold]2.[/bold] Political Victory (e.g., election result)")
        console.print("  [bold]3.[/bold] Religious Announcement (e.g., festival declaration)\n")

        p_choice = IntPrompt.ask("Select protocol", default=1)
        protocols = ["sports_victory_night", "political_win", "religious_announcement"]
        idx = min(max(p_choice - 1, 0), 2)
        activate_protocol(protocols[idx])

    elif choice == 4:
        console.print("\n[bold]Medical Emergency Corridor -- Find shortest safe path to exit.[/bold]\n")
        console.print("[dim]Uses Dijkstra's algorithm on the venue zone map.[/dim]\n")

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

        console.print("[bold]Available zones:[/bold] " + ", ".join(sorted(zone_map.keys())))
        incident = Prompt.ask("Incident zone (where emergency occurred)", default="FIELD")
        exit_z = Prompt.ask("Exit/ambulance zone (destination)", default="EXIT_AMBULANCE")
        find_emergency_corridor(zone_map, incident, exit_z)

    elif choice == 5:
        console.print("\n[bold]Last-Minute Broadcast Simulator -- Test emergency alert delivery.[/bold]\n")
        console.print("[dim]Simulates sending alerts to attendees and tracks delivery rates.[/dim]\n")

        console.print("  [bold]1.[/bold] Emergency evacuation alert")
        console.print("  [bold]2.[/bold] Crowd management advisory")
        console.print("  [bold]3.[/bold] Custom message\n")

        msg_choice = IntPrompt.ask("Select message type", default=1)
        if msg_choice == 1:
            msg = "EMERGENCY: Evacuate immediately through Gates A, C, and D. Do not run. Follow staff instructions."
        elif msg_choice == 2:
            msg = "ADVISORY: High crowd density detected at Gate B. Please use Gates A and C instead. Thank you."
        else:
            msg = Prompt.ask("Enter your alert message", default="Important announcement: Please follow staff directions.")

        target = Prompt.ask("Target group", default="All event attendees")
        num = IntPrompt.ask("Number of attendees to simulate", default=500)
        broadcast_simulator(alert_message=msg, target_group=target, num_attendees=num)

    elif choice == 6:
        from crowdsafe.models.rare_solver import run_rare_solver
        run_rare_solver()


def option_7_cctv_monitor():
    """Run futuristic CCTV monitoring with HUD overlay and command center dashboard."""
    from crowdsafe.models.visual_monitor import run_visual_monitor

    console.print("\n[bold magenta]=== CCTV Live Monitoring v2.0 ===[/bold magenta]\n")
    console.print("[dim]Opens TWO futuristic windows:[/dim]")
    console.print("[dim]  1. VIDEO FEED -- HUD overlay with tracking IDs, corner brackets, scan line[/dim]")
    console.print("[dim]  2. COMMAND CENTER -- radar charts, circular gauges, heat maps, predictive trends[/dim]")
    console.print("[dim]Press 'q' in any window to stop. PDF auto-generates.[/dim]\n")

    console.print("  [bold]1.[/bold] Webcam (default camera)")
    console.print("  [bold]2.[/bold] Video file")
    console.print("  [bold]3.[/bold] RTSP stream URL")
    console.print("  [bold]4.[/bold] YouTube live stream or video URL")
    console.print("  [bold]5.[/bold] LIVE SIMULATION -- Watch the full threat cycle (SAFE → CRITICAL → RECOVER)\n")

    source_type = IntPrompt.ask("Select source type", default=5)

    if source_type == 5:
        zone_name = Prompt.ask("Zone name", default="ZONE-ALPHA")
        area_sqm = float(Prompt.ask("Zone area in sqm", default="500"))
        event_name = Prompt.ask("Event name", default="SIMULATION DEMO")
        venue_name = Prompt.ask("Venue name", default="DEMO SECTOR")

        console.print("\n[bold magenta]Starting LIVE SIMULATION...[/bold magenta]")
        console.print("[dim]Watch the dashboard transition through all threat levels.[/dim]\n")

        monitor = run_visual_monitor(
            source=0,
            zone_name=zone_name,
            area_sqm=area_sqm,
            event_name=event_name,
            venue_name=venue_name,
            conf=0.4,
            export_pdf=True,
            simulation_mode=True,
        )
        return

    if source_type == 1:
        cam_idx = IntPrompt.ask("Camera index (0 = default webcam)", default=0)
        source = cam_idx
    elif source_type == 2:
        file_path = Prompt.ask("Video file path", default="test_video.mp4")
        source = file_path
    elif source_type == 3:
        rtsp_url = Prompt.ask("RTSP URL", default="rtsp://admin:password@192.168.1.100:554/stream")
        source = rtsp_url
    else:
        yt_url = Prompt.ask("YouTube URL", default="https://www.youtube.com/watch?v=plnkjKbXZaE")
        source = yt_url

    zone_name = Prompt.ask("Zone name", default="ZONE-ALPHA")
    area_sqm = float(Prompt.ask("Zone area in sqm", default="500"))
    event_name = Prompt.ask("Event name", default="OPERATION CROWDSAFE")
    venue_name = Prompt.ask("Venue name", default="SECTOR-7")
    conf = float(Prompt.ask("YOLO confidence threshold (0.1-0.9)", default="0.4"))

    console.print("\n[bold magenta]Initializing visual monitor...[/bold magenta]")
    console.print("[dim]Two windows will open. Press 'q' to stop.[/dim]\n")

    monitor = run_visual_monitor(
        source=source,
        zone_name=zone_name,
        area_sqm=area_sqm,
        event_name=event_name,
        venue_name=venue_name,
        conf=conf,
        export_pdf=True,
    )


def main():
    """Main entry point for the CrowdSafe Engine CLI."""
    while True:
        console.clear()
        print_banner()
        print_menu()

        try:
            choice = IntPrompt.ask("Enter your choice", default=7)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Exiting...[/yellow]")
            break

        if choice == 1:
            option_1_risk_analysis()
        elif choice == 2:
            option_2_crowd_density()
        elif choice == 3:
            option_3_social_surge()
        elif choice == 4:
            option_4_permit_check()
        elif choice == 5:
            option_5_incident_report()
        elif choice == 6:
            option_6_rare_solver()
        elif choice == 7:
            option_7_cctv_monitor()
        elif choice == 8:
            console.print("\n[bold green]Thank you for using CrowdSafe Engine. Stay safe![/bold green]\n")
            break
        else:
            console.print("[bold red]Invalid option. Please try again.[/bold red]")

        Prompt.ask("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
