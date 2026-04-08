import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
    PageBreak,
)


def export_incident_report_pdf(report_data, output_path=None):
    """Export an incident report to PDF using reportlab."""
    if output_path is None:
        os.makedirs("reports", exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"reports/incident_report_{ts}.pdf"

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "CS_CustomTitle",
            parent=styles["Heading1"],
            fontSize=22,
            spaceAfter=6,
            textColor=colors.HexColor("#1a1a2e"),
        )
    )
    styles.add(
        ParagraphStyle(
            "CS_SectionHeader",
            parent=styles["Heading2"],
            fontSize=14,
            spaceAfter=8,
            textColor=colors.HexColor("#16213e"),
        )
    )
    styles.add(
        ParagraphStyle(
            "CS_BodyText",
            parent=styles["Normal"],
            fontSize=10,
            spaceAfter=4,
        )
    )

    story = []

    story.append(Paragraph("CrowdSafe Engine - Incident Report", styles["CS_CustomTitle"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["CS_BodyText"]))
    story.append(Spacer(1, 12))

    event_info = report_data.get("event_info", {})
    story.append(Paragraph("Event Information", styles["CS_SectionHeader"]))
    info_rows = [["Field", "Value"]]
    for key, val in event_info.items():
        info_rows.append([str(key), str(val)])
    info_table = Table(info_rows, colWidths=[2.5 * inch, 4 * inch])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f0f0f0")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 16))

    risk_score = report_data.get("risk_score", "N/A")
    risk_level = report_data.get("risk_level", "N/A")
    story.append(Paragraph("Risk Assessment", styles["CS_SectionHeader"]))
    story.append(Paragraph(f"Risk Score: {risk_score} | Risk Level: {risk_level}", styles["CS_BodyText"]))
    story.append(Spacer(1, 12))

    density_log = report_data.get("density_log", [])
    if density_log:
        story.append(Paragraph("Crowd Density Timeline", styles["CS_SectionHeader"]))
        density_rows = [["Time", "Zone", "People", "Density", "Status"]]
        for entry in density_log:
            ts = entry.get("timestamp", "")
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
                density_rows.append(
                    [
                        ts,
                        zone.get("zone_id", ""),
                        str(zone.get("people", 0)),
                        f"{density:.2f}",
                        status,
                    ]
                )
        density_table = Table(density_rows, colWidths=[1.3 * inch, 1.3 * inch, 0.8 * inch, 0.8 * inch, 1 * inch])
        density_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8f8f8")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0f0f0")]),
                ]
            )
        )
        story.append(density_table)
        story.append(Spacer(1, 12))

    audit_trail = report_data.get("audit_trail", [])
    if audit_trail:
        story.append(Paragraph("Audit Trail", styles["CS_SectionHeader"]))
        audit_rows = [["Role", "Action", "Time", "Remarks"]]
        for entry in audit_trail:
            audit_rows.append(
                [
                    entry.get("role", ""),
                    entry.get("action", ""),
                    entry.get("timestamp", ""),
                    entry.get("remarks", ""),
                ]
            )
        audit_table = Table(audit_rows, colWidths=[1 * inch, 1.3 * inch, 1.3 * inch, 2.5 * inch])
        audit_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8f8f8")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(audit_table)
        story.append(Spacer(1, 12))

    incidents = report_data.get("incidents", [])
    if incidents:
        story.append(Paragraph("Historical Incidents", styles["CS_SectionHeader"]))
        inc_rows = [["ID", "Date", "Type", "Crowd", "Injuries", "Outcome"]]
        for inc in incidents:
            inc_rows.append(
                [
                    inc.get("incident_id", ""),
                    inc.get("date", ""),
                    inc.get("event_type", ""),
                    str(inc.get("crowd_count", 0)),
                    str(inc.get("injuries", 0)),
                    inc.get("outcome", ""),
                ]
            )
        inc_table = Table(inc_rows, colWidths=[0.7 * inch, 0.9 * inch, 0.9 * inch, 0.8 * inch, 0.8 * inch, 2 * inch])
        inc_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8f8f8")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(inc_table)
        story.append(Spacer(1, 12))

    summary = report_data.get("summary", "")
    if summary:
        story.append(Paragraph("Incident Summary", styles["CS_SectionHeader"]))
        story.append(Paragraph(summary, styles["CS_BodyText"]))

    doc.build(story)
    return output_path


def export_city_stats_pdf(stats, output_path=None):
    """Export anonymized city-wide statistics to PDF."""
    if output_path is None:
        os.makedirs("reports", exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"reports/city_stats_{ts}.pdf"

    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "CS_CustomTitle",
            parent=styles["Heading1"],
            fontSize=22,
            spaceAfter=6,
            textColor=colors.HexColor("#1a1a2e"),
        )
    )
    styles.add(
        ParagraphStyle(
            "CS_SectionHeader",
            parent=styles["Heading2"],
            fontSize=14,
            spaceAfter=8,
            textColor=colors.HexColor("#16213e"),
        )
    )
    styles.add(
        ParagraphStyle(
            "CS_BodyText",
            parent=styles["Normal"],
            fontSize=10,
            spaceAfter=4,
        )
    )

    story = []
    story.append(Paragraph("CrowdSafe Engine - City-Wide Safety Statistics", styles["CS_CustomTitle"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles["CS_BodyText"]))
    story.append(Paragraph("[i]All data is anonymized and aggregated for pattern analysis.[/i]", styles["CS_BodyText"]))
    story.append(Spacer(1, 16))

    story.append(Paragraph("Overview", styles["CS_SectionHeader"]))
    story.append(Paragraph(f"Total Incidents Analyzed: {stats.get('total_incidents', 0)}", styles["CS_BodyText"]))
    story.append(Paragraph(f"Total Injuries: {stats.get('total_injuries', 0)}", styles["CS_BodyText"]))
    story.append(Paragraph(f"Total Fatalities: {stats.get('total_deaths', 0)}", styles["CS_BodyText"]))
    story.append(Paragraph(f"Average Response Time: {stats.get('avg_response_time', 0):.1f} minutes", styles["CS_BodyText"]))
    story.append(Spacer(1, 12))

    event_risks = stats.get("event_type_risks", {})
    if event_risks:
        story.append(Paragraph("Risk by Event Type", styles["CS_SectionHeader"]))
        risk_rows = [["Event Type", "Avg Risk Score", "Incidents"]]
        for etype, data in event_risks.items():
            risk_rows.append([etype, f"{data.get('avg_risk', 0):.1f}", str(data.get("count", 0))])
        risk_table = Table(risk_rows, colWidths=[2 * inch, 2 * inch, 2 * inch])
        risk_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16213e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                ]
            )
        )
        story.append(risk_table)
        story.append(Spacer(1, 12))

    peak_hours = stats.get("peak_hours", {})
    if peak_hours:
        story.append(Paragraph("Peak Incident Hours", styles["CS_SectionHeader"]))
        for hour, count in sorted(peak_hours.items(), key=lambda x: x[1], reverse=True):
            bar = "#" * count
            story.append(Paragraph(f"{hour}:00 - {bar} ({count} incidents)", styles["CS_BodyText"]))
        story.append(Spacer(1, 12))

    doc.build(story)
    return output_path
