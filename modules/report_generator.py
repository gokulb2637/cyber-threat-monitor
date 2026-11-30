import csv
import io
from datetime import datetime, timezone
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from database.db import db
from database.models import Log, Incident, BlockedIP, ReportHistory


class ReportGenerator:
    """Generates daily security summaries and exports to CSV and PDF."""

    @staticmethod
    def gather_report_metrics(start_date=None, end_date=None):
        """Calculates security metrics from actual database records within the given date window."""
        log_query = Log.query
        inc_query = Incident.query

        if start_date:
            log_query = log_query.filter(Log.timestamp >= start_date)
            inc_query = inc_query.filter(Incident.first_detected >= start_date)
        if end_date:
            log_query = log_query.filter(Log.timestamp <= end_date)
            inc_query = inc_query.filter(Incident.last_detected <= end_date)

        total_logs = log_query.count()
        success_logins = log_query.filter(Log.event_type == "LOGIN_SUCCESS").count()
        failed_logins = log_query.filter(Log.event_type == "LOGIN_FAILED").count()
        
        # Suspicious IPs: count distinct IPs from incidents or blocked list
        incident_ips = {r[0] for r in inc_query.with_entities(Incident.source_ip).distinct().all()}
        blocked_ips_count = BlockedIP.query.count()

        total_incidents = inc_query.count()

        # Severity distribution
        crit_count = inc_query.filter(Incident.severity == "CRITICAL").count()
        high_count = inc_query.filter(Incident.severity == "HIGH").count()
        med_count = inc_query.filter(Incident.severity == "MEDIUM").count()
        low_count = inc_query.filter(Incident.severity == "LOW").count()

        # Incident types distribution
        incidents = inc_query.order_by(Incident.created_at.desc()).all()
        type_counts = {}
        ml_anomalies_count = 0
        for inc in incidents:
            type_counts[inc.incident_type] = type_counts.get(inc.incident_type, 0) + 1
            if inc.incident_type == "ML_ANOMALY":
                ml_anomalies_count += 1

        # Security posture summary text
        if crit_count > 0:
            posture = "CRITICAL THREAT LEVEL: Immediate administrator triage required due to critical correlated attacks."
        elif high_count > 3:
            posture = "ELEVATED ALERT LEVEL: Significant threat volume observed, including repeated brute force or blacklisted traffic."
        elif total_incidents > 0:
            posture = "MODERATE: Normal system baseline with localized security anomalies under investigation."
        else:
            posture = "NORMAL: No anomalous or suspicious activity detected during this reporting period."

        return {
            "start_date": start_date,
            "end_date": end_date,
            "total_logs": total_logs,
            "success_logins": success_logins,
            "failed_logins": failed_logins,
            "suspicious_ips_count": len(incident_ips),
            "blocked_ips_configured": blocked_ips_count,
            "total_incidents": total_incidents,
            "severity_counts": {
                "CRITICAL": crit_count,
                "HIGH": high_count,
                "MEDIUM": med_count,
                "LOW": low_count,
            },
            "type_counts": type_counts,
            "ml_anomalies_count": ml_anomalies_count,
            "incidents": incidents[:25],  # top 25 recent for report display
            "security_posture": posture,
        }

    @classmethod
    def generate_csv(cls, metrics, output_path=None):
        """Generates CSV report string or file."""
        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow(["CYBERSECURITY SOC MONITORING REPORT"])
        writer.writerow(["Generated At", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")])
        start_str = metrics["start_date"].strftime("%Y-%m-%d %H:%M:%S") if metrics["start_date"] else "All Time"
        end_str = metrics["end_date"].strftime("%Y-%m-%d %H:%M:%S") if metrics["end_date"] else "Present"
        writer.writerow(["Reporting Period", f"{start_str} to {end_str}"])
        writer.writerow([])

        writer.writerow(["METRIC", "VALUE"])
        writer.writerow(["Total Logs Analyzed", metrics["total_logs"]])
        writer.writerow(["Successful Logins", metrics["success_logins"]])
        writer.writerow(["Failed Logins", metrics["failed_logins"]])
        writer.writerow(["Suspicious Source IPs", metrics["suspicious_ips_count"]])
        writer.writerow(["Configured Blocked IPs", metrics["blocked_ips_configured"]])
        writer.writerow(["Total Security Incidents", metrics["total_incidents"]])
        writer.writerow(["Critical Severity Incidents", metrics["severity_counts"]["CRITICAL"]])
        writer.writerow(["High Severity Incidents", metrics["severity_counts"]["HIGH"]])
        writer.writerow(["Medium Severity Incidents", metrics["severity_counts"]["MEDIUM"]])
        writer.writerow(["Low Severity Incidents", metrics["severity_counts"]["LOW"]])
        writer.writerow(["ML Isolation Forest Anomalies", metrics["ml_anomalies_count"]])
        writer.writerow(["Overall Posture", metrics["security_posture"]])
        writer.writerow([])

        writer.writerow(["KEY INCIDENTS"])
        writer.writerow(["Incident ID", "Type", "Source IP", "Severity", "Method", "Status", "First Detected", "Description"])
        for inc in metrics["incidents"]:
            writer.writerow([
                inc.id,
                inc.incident_type,
                inc.source_ip,
                inc.severity,
                inc.detection_method,
                inc.status,
                inc.first_detected.strftime("%Y-%m-%d %H:%M:%S") if inc.first_detected else "",
                inc.description,
            ])

        csv_content = output.getvalue()
        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(csv_content)

        return csv_content

    @classmethod
    def generate_pdf(cls, metrics, output_path):
        """Generates a professional SOC executive security report in PDF format."""
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#0f172a"),
            fontName="Helvetica-Bold",
        )
        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569"),
        )
        h2_style = ParagraphStyle(
            "ReportH2",
            parent=styles["Heading2"],
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#1e293b"),
            fontName="Helvetica-Bold",
            spaceBefore=10,
            spaceAfter=6,
        )
        cell_style = ParagraphStyle(
            "ReportCell",
            parent=styles["Normal"],
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#334155"),
        )
        bold_cell_style = ParagraphStyle(
            "ReportBoldCell",
            parent=cell_style,
            fontName="Helvetica-Bold",
        )

        elements = []

        # Header Title
        elements.append(Paragraph("AI-Based Cybersecurity Threat Detection Platform", title_style))
        gen_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        start_str = metrics["start_date"].strftime("%Y-%m-%d %H:%M") if metrics["start_date"] else "All Time"
        end_str = metrics["end_date"].strftime("%Y-%m-%d %H:%M") if metrics["end_date"] else "Present"
        elements.append(Paragraph(f"Security Operations Center (SOC) Daily Incident & Monitoring Report | Generated: {gen_time}", subtitle_style))
        elements.append(Paragraph(f"Reporting Scope: <b>{start_str}</b> to <b>{end_str}</b>", subtitle_style))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1"), spaceAfter=12))

        # Executive Summary Box
        elements.append(Paragraph("Executive Summary & Security Posture", h2_style))
        posture_para = Paragraph(f"<b>Overall Security Assessment:</b> {metrics['security_posture']}", cell_style)
        elements.append(posture_para)
        elements.append(Spacer(1, 10))

        # Metrics Summary Table
        elements.append(Paragraph("Monitoring & Threat Detection Metrics", h2_style))
        metrics_data = [
            [
                Paragraph("<b>Metric</b>", bold_cell_style),
                Paragraph("<b>Count / Value</b>", bold_cell_style),
                Paragraph("<b>Metric</b>", bold_cell_style),
                Paragraph("<b>Count / Value</b>", bold_cell_style),
            ],
            [
                Paragraph("Total Logs Analyzed", cell_style),
                Paragraph(str(metrics["total_logs"]), bold_cell_style),
                Paragraph("Total Incidents Flagged", cell_style),
                Paragraph(str(metrics["total_incidents"]), bold_cell_style),
            ],
            [
                Paragraph("Successful Logins", cell_style),
                Paragraph(str(metrics["success_logins"]), cell_style),
                Paragraph("Critical Threats", cell_style),
                Paragraph(f"<font color='#dc3545'><b>{metrics['severity_counts']['CRITICAL']}</b></font>", bold_cell_style),
            ],
            [
                Paragraph("Failed Login Attempts", cell_style),
                Paragraph(str(metrics["failed_logins"]), cell_style),
                Paragraph("High Severity Alerts", cell_style),
                Paragraph(f"<font color='#fd7e14'><b>{metrics['severity_counts']['HIGH']}</b></font>", bold_cell_style),
            ],
            [
                Paragraph("Suspicious Source IPs", cell_style),
                Paragraph(str(metrics["suspicious_ips_count"]), cell_style),
                Paragraph("Medium Severity Alerts", cell_style),
                Paragraph(str(metrics["severity_counts"]["MEDIUM"]), cell_style),
            ],
            [
                Paragraph("Configured Blacklisted IPs", cell_style),
                Paragraph(str(metrics["blocked_ips_configured"]), cell_style),
                Paragraph("ML Isolation Forest Anomalies", cell_style),
                Paragraph(str(metrics["ml_anomalies_count"]), cell_style),
            ],
        ]

        t_metrics = Table(metrics_data, colWidths=[140, 110, 150, 110])
        t_metrics.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_metrics)
        elements.append(Spacer(1, 14))

        # Recent Incidents Table
        elements.append(Paragraph("Key Security Incidents", h2_style))
        inc_headers = [
            Paragraph("<b>ID</b>", bold_cell_style),
            Paragraph("<b>Type</b>", bold_cell_style),
            Paragraph("<b>Source IP</b>", bold_cell_style),
            Paragraph("<b>Severity</b>", bold_cell_style),
            Paragraph("<b>Method</b>", bold_cell_style),
            Paragraph("<b>Status</b>", bold_cell_style),
            Paragraph("<b>Description</b>", bold_cell_style),
        ]
        inc_rows = [inc_headers]

        if not metrics["incidents"]:
            inc_rows.append([
                Paragraph("N/A", cell_style),
                Paragraph("None", cell_style),
                Paragraph("None", cell_style),
                Paragraph("NORMAL", cell_style),
                Paragraph("N/A", cell_style),
                Paragraph("N/A", cell_style),
                Paragraph("No security incidents detected during this interval.", cell_style),
            ])
        else:
            for inc in metrics["incidents"][:15]:
                sev_color = "#dc3545" if inc.severity == "CRITICAL" else ("#fd7e14" if inc.severity == "HIGH" else "#334155")
                inc_rows.append([
                    Paragraph(str(inc.id), cell_style),
                    Paragraph(inc.incident_type.replace("_", " "), cell_style),
                    Paragraph(inc.source_ip, cell_style),
                    Paragraph(f"<font color='{sev_color}'><b>{inc.severity}</b></font>", cell_style),
                    Paragraph(inc.detection_method.replace("_", " "), cell_style),
                    Paragraph(inc.status, cell_style),
                    Paragraph(inc.description[:100] + ("..." if len(inc.description) > 100 else ""), cell_style),
                ])

        t_inc = Table(inc_rows, colWidths=[25, 80, 85, 55, 65, 55, 145])
        t_inc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_inc)
        elements.append(Spacer(1, 14))

        # Footer note
        elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#94a3b8"), spaceAfter=6))
        elements.append(Paragraph("Confidential SOC Internal Document. Generated automatically by AI-Based Cybersecurity Threat Monitor.", subtitle_style))

        doc.build(elements)
        return output_path
