"""
CrowdSafe Engine - Permit Compliance & Auto-Rejection Logic
Multi-role permit approval workflow with audit trail.
"""

from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

console = Console()


class PermitChecker:
    """Manages permit compliance checking and multi-role approval workflow."""

    def __init__(self, event_data):
        self.event_data = event_data
        self.status = "SUBMITTED"
        self.audit_trail = []
        self.rejection_reason = None

    def _log_audit(self, role, action, remarks=""):
        """Add an entry to the audit trail."""
        self.audit_trail.append(
            {
                "role": role,
                "action": action,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "remarks": remarks,
            }
        )

    def auto_check(self):
        """
        Run automatic rejection checks.
        Returns True if passed, False if rejected.
        """
        self._log_audit("SYSTEM", "AUTO_CHECK_START", "Running automatic compliance checks")

        expected = self.event_data.get("expected_crowd", 0)
        capacity = self.event_data.get("venue_capacity", 1)
        crowd_ratio = expected / capacity

        if crowd_ratio > 0.9:
            reason = f"Crowd exceeds safe capacity threshold (ratio: {crowd_ratio:.2f})"
            self.status = "AUTO_REJECTED"
            self.rejection_reason = reason
            self._log_audit("SYSTEM", "AUTO_REJECT", reason)
            return False

        if not self.event_data.get("has_permission", False):
            reason = "No official permission obtained"
            self.status = "AUTO_REJECTED"
            self.rejection_reason = reason
            self._log_audit("SYSTEM", "AUTO_REJECT", reason)
            return False

        contacts = self.event_data.get("emergency_contacts", [])
        if not contacts:
            reason = "No emergency contacts provided"
            self.status = "AUTO_REJECTED"
            self.rejection_reason = reason
            self._log_audit("SYSTEM", "AUTO_REJECT", reason)
            return False

        self.status = "PENDING_APPROVAL"
        self._log_audit("SYSTEM", "AUTO_CHECK_PASS", "All automatic checks passed")
        return True

    def police_review(self, approve=True, remarks=""):
        """Police department review step."""
        if self.status == "AUTO_REJECTED":
            console.print("[red]Cannot review: permit was auto-rejected.[/red]")
            return

        if approve:
            self.status = "PENDING_GOVERNMENT"
            self._log_audit("POLICE", "APPROVED", remarks or "Police clearance granted")
        else:
            self.status = "REJECTED"
            self.rejection_reason = remarks or "Police review: not approved"
            self._log_audit("POLICE", "REJECTED", self.rejection_reason)

    def government_review(self, approve=True, remarks=""):
        """Government final review step."""
        if self.status not in ("PENDING_GOVERNMENT",):
            console.print(f"[red]Cannot review: current status is {self.status}.[/red]")
            return

        if approve:
            self.status = "APPROVED"
            self._log_audit("GOVERNMENT", "FINAL_APPROVED", remarks or "Government final approval granted")
        else:
            self.status = "OVERRIDE_REJECTED"
            self.rejection_reason = remarks or "Government override: rejected"
            self._log_audit("GOVERNMENT", "OVERRIDE_REJECTED", self.rejection_reason)

    def print_audit_trail(self):
        """Print the full audit trail as a formatted table."""
        console.print("\n[bold cyan]=== Permit Audit Trail ===[/bold cyan]\n")

        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("#", justify="center")
        table.add_column("Role")
        table.add_column("Action")
        table.add_column("Timestamp")
        table.add_column("Remarks")

        for i, entry in enumerate(self.audit_trail, 1):
            table.add_row(
                str(i),
                entry["role"],
                entry["action"],
                entry["timestamp"],
                entry["remarks"],
            )

        console.print(table)

    def print_status(self):
        """Print current permit status."""
        status_colors = {
            "SUBMITTED": "blue",
            "PENDING_APPROVAL": "yellow",
            "PENDING_GOVERNMENT": "yellow",
            "APPROVED": "green",
            "REJECTED": "red",
            "AUTO_REJECTED": "red",
            "OVERRIDE_REJECTED": "red",
        }
        color = status_colors.get(self.status, "white")

        panel = Panel(
            Text(
                f"Event: {self.event_data.get('venue_name', 'Unknown')}\n"
                f"Status: [{color}][bold]{self.status}[/{color}]\n"
                f"{'Reason: ' + self.rejection_reason if self.rejection_reason else ''}",
                style=color,
            ),
            title="[bold]Permit Status[/bold]",
            border_style=color,
        )
        console.print(panel)

    def get_result(self):
        """Return a dict with the full permit check result."""
        return {
            "event_data": self.event_data,
            "status": self.status,
            "rejection_reason": self.rejection_reason,
            "audit_trail": self.audit_trail,
        }


def run_permit_check(event_data=None):
    """
    Run a full permit compliance check interactively.

    Args:
        event_data: Optional event dict. Uses defaults if None.

    Returns:
        PermitChecker instance with results.
    """
    if event_data is None:
        event_data = {
            "venue_name": "M. Chinnaswamy Stadium",
            "expected_crowd": 45000,
            "venue_capacity": 40000,
            "has_permission": True,
            "emergency_contacts": ["Police: 100", "Ambulance: 108"],
        }

    console.print("\n[bold cyan]=== CrowdSafe Permit Compliance Checker ===[/bold cyan]\n")

    checker = PermitChecker(event_data)

    console.print(f"[bold]Event:[/bold] {event_data.get('venue_name', 'Unknown')}")
    console.print(f"[bold]Expected Crowd:[/bold] {event_data.get('expected_crowd', 0):,}")
    console.print(f"[bold]Venue Capacity:[/bold] {event_data.get('venue_capacity', 0):,}")
    ratio = event_data.get("expected_crowd", 0) / max(event_data.get("venue_capacity", 1), 1)
    console.print(f"[bold]Crowd Ratio:[/bold] {ratio:.2f}")
    console.print("")

    console.print("[bold]Step 1: Automatic Compliance Check[/bold]")
    passed = checker.auto_check()

    if not passed:
        console.print(f"[bold red]AUTO-REJECTED:[/bold red] {checker.rejection_reason}")
        checker.print_audit_trail()
        return checker

    console.print("[bold green]Auto-check passed. Status: PENDING_APPROVAL[/bold green]")

    console.print("\n[bold]Step 2: Police Review[/bold]")
    checker.police_review(approve=True, remarks="Police clearance granted after site inspection")
    console.print(f"[bold]Police Status:[/bold] {checker.status}")

    if checker.status == "REJECTED":
        checker.print_audit_trail()
        return checker

    console.print("\n[bold]Step 3: Government Final Review[/bold]")
    checker.government_review(approve=True, remarks="Final approval granted with conditions")
    console.print(f"[bold]Government Status:[/bold] {checker.status}")

    checker.print_status()
    checker.print_audit_trail()

    return checker


if __name__ == "__main__":
    run_permit_check()
