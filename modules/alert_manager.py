from datetime import datetime, timezone, timedelta
from database.db import db
from database.models import Incident, Alert, AuditLog
from modules.severity import SeverityClassifier


class AlertManager:
    """Centralized manager for incident persistence, deduplication, and alert generation."""

    @staticmethod
    def process_detections(detections_list, username="System Detection"):
        """Evaluates detected threats, checks deduplication, saves Incidents and generates Alerts.

        Args:
            detections_list: list of incident dicts
            username: creator/detector label

        Returns:
            list[Incident]: Newly created Incident objects.
        """
        if not detections_list:
            return []

        # Correlate and escalate compound threats
        correlated_detections = SeverityClassifier.evaluate_combined_threats(detections_list)

        created_incidents = []

        for item in correlated_detections:
            ip = item.get("source_ip")
            itype = item.get("incident_type")
            sev = item.get("severity", "MEDIUM")
            method = item.get("detection_method", "RULE_BASED")
            desc = item.get("description", "")
            first_time = item.get("first_detected") or datetime.now(timezone.utc)
            last_time = item.get("last_detected") or datetime.now(timezone.utc)
            obs_val = item.get("observed_value")
            thresh_val = item.get("threshold_value")

            # Deduplication: Check if there is an existing Open or Investigating incident for this IP and type
            # within the last 10 minutes
            recent_threshold = datetime.now(timezone.utc) - timedelta(minutes=10)
            existing_incident = (
                Incident.query.filter(
                    Incident.source_ip == ip,
                    Incident.incident_type == itype,
                    Incident.status.in_(["Open", "Investigating"]),
                    Incident.last_detected >= recent_threshold,
                )
                .order_by(Incident.last_detected.desc())
                .first()
            )

            if existing_incident:
                # Update existing incident last_detected timestamp and observed value
                existing_incident.last_detected = last_time
                existing_incident.observed_value = obs_val
                # Update severity if escalated
                if SeverityClassifier.get_weight(sev) > SeverityClassifier.get_weight(existing_incident.severity):
                    existing_incident.severity = sev
                    existing_incident.description = desc
                continue

            # Create new Incident
            new_incident = Incident(
                incident_type=itype,
                source_ip=ip,
                severity=sev,
                detection_method=method,
                description=desc,
                observed_value=obs_val,
                threshold_value=thresh_val,
                first_detected=first_time,
                last_detected=last_time,
                status="Open",
            )
            db.session.add(new_incident)
            db.session.flush()  # Generate new_incident.id

            # Create Alert linked to Incident
            title = f"{sev} Alert: {itype.replace('_', ' ').title()} from {ip}"
            new_alert = Alert(
                incident_id=new_incident.id,
                title=title,
                message=desc,
                severity=sev,
                detection_method=method,
                source_ip=ip,
                is_read=False,
            )
            db.session.add(new_alert)

            # Audit Log
            audit = AuditLog(
                username=username,
                action="SECURITY_ALERT_GENERATED",
                entity_type="Incident",
                entity_id=new_incident.id,
                details=f"Generated {sev} incident for {ip} [{itype}]",
            )
            db.session.add(audit)

            created_incidents.append(new_incident)

        db.session.commit()
        return created_incidents

    @staticmethod
    def get_unread_count():
        """Returns the number of unread alerts."""
        return Alert.query.filter_by(is_read=False).count()

    @staticmethod
    def mark_alert_read(alert_id):
        """Marks a specific alert as read."""
        alert = db.session.get(Alert, alert_id)
        if alert:
            alert.is_read = True
            db.session.commit()
            return True
        return False

    @staticmethod
    def mark_all_alerts_read():
        """Marks all unread alerts as read."""
        Alert.query.filter_by(is_read=False).update({"is_read": True})
        db.session.commit()
        return True
