"""
Alerting system for the Trusted News Service MLOps platform.

Provides automated notifications for SLO violations, system health issues,
and performance anomalies to ensure proactive monitoring and response.
"""

import logging
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)


@dataclass
class AlertRule:
    """Configuration for an alert rule."""

    name: str
    condition: str  # e.g., "slo_violation", "health_degraded",
    # "traffic_optimization"
    severity: str  # "low", "medium", "high", "critical"
    description: str = ""  # Human-readable description of the alert rule
    enabled: bool = True
    cooldown_minutes: int = 15  # Minimum time between alerts
    channels: List[str] = None  # ["email", "slack", "webhook"]

    def __post_init__(self):
        if self.channels is None:
            self.channels = ["email"]


@dataclass
class Alert:
    """Represents an alert instance."""

    id: str
    rule_name: str
    severity: str
    title: str
    message: str
    context: Dict[str, Any]
    timestamp: datetime
    condition: str = ""  # The condition that triggered this alert
    resolved: bool = False
    resolved_at: Optional[datetime] = None


class AlertManager:
    """Manages alert rules, detection, and notifications."""

    def __init__(self, config_path: str = "config/alert_config.json"):
        self.config_path = config_path
        self.alerts: Dict[str, Alert] = {}
        self.rules: Dict[str, AlertRule] = {}
        self.last_alert_times: Dict[str, datetime] = {}

        # Email configuration
        self.smtp_server = os.getenv("ALERT_SMTP_SERVER", "smtp.gmail.com")
        self.smtp_port = int(os.getenv("ALERT_SMTP_PORT", "587"))
        self.smtp_username = os.getenv("ALERT_SMTP_USERNAME")
        self.smtp_password = os.getenv("ALERT_SMTP_PASSWORD")
        self.alert_email_from = os.getenv("ALERT_EMAIL_FROM", self.smtp_username)
        self.alert_email_to = os.getenv("ALERT_EMAIL_TO", "").split(",")

        # Slack configuration
        self.slack_webhook_url = os.getenv("ALERT_SLACK_WEBHOOK_URL")

        # Webhook configuration
        self.webhook_url = os.getenv("ALERT_WEBHOOK_URL")

        self.load_config()

    def load_config(self):
        """Load alert configuration from file."""
        if not os.path.exists(self.config_path):
            # Create default configuration
            self._create_default_config()
            return

        try:
            with open(self.config_path, "r") as f:
                config = json.load(f)

            # Load rules
            for rule_data in config.get("rules", []):
                rule = AlertRule(**rule_data)
                self.rules[rule.name] = rule

            # Load existing alerts
            for alert_data in config.get("alerts", []):
                # Convert string timestamps to datetime objects
                if "timestamp" in alert_data and isinstance(
                    alert_data["timestamp"], str
                ):
                    alert_data["timestamp"] = datetime.fromisoformat(
                        alert_data["timestamp"]
                    )
                if (
                    "resolved_at" in alert_data
                    and alert_data["resolved_at"]
                    and isinstance(alert_data["resolved_at"], str)
                ):
                    alert_data["resolved_at"] = datetime.fromisoformat(
                        alert_data["resolved_at"]
                    )

                alert = Alert(**alert_data)
                self.alerts[alert.id] = alert

            # Load last alert times
            for rule_name, timestamp_str in config.get("last_alert_times", {}).items():
                if isinstance(timestamp_str, str):
                    self.last_alert_times[rule_name] = datetime.fromisoformat(
                        timestamp_str
                    )

            logger.info(
                f"Loaded {len(self.rules)} alert rules and "
                f"{len(self.alerts)} alerts"
            )

        except Exception as e:
            logger.error(f"Error loading alert config: {e}")
            self._create_default_config()

    def _create_default_config(self):
        """Create default alert configuration."""
        self.rules = {
            "slo_violation": AlertRule(
                name="slo_violation",
                condition="slo_violation",
                severity="high",
                description="Alert when Service Level Objectives (SLOs) are violated, indicating degraded service quality",
                cooldown_minutes=10,
                channels=["email", "slack"],
            ),
            "health_degraded": AlertRule(
                name="health_degraded",
                condition="health_degraded",
                severity="critical",
                description="Critical alert when model health status changes to degraded or unhealthy",
                cooldown_minutes=5,
                channels=["email", "slack", "webhook"],
            ),
            "traffic_optimization": AlertRule(
                name="traffic_optimization",
                condition="traffic_optimization",
                severity="medium",
                description="Alert when traffic distribution is automatically optimized due to performance issues",
                cooldown_minutes=30,
                channels=["email"],
            ),
            "model_performance": AlertRule(
                name="model_performance",
                condition="model_performance",
                severity="medium",
                description="Alert when model performance metrics fall below acceptable thresholds",
                cooldown_minutes=60,
                channels=["email"],
            ),
        }

        # Save default config
        self.save_config()
        logger.info("Created default alert configuration")

    def save_config(self):
        """Save current configuration to file."""
        config = {
            "rules": [asdict(rule) for rule in self.rules.values()],
            "alerts": [asdict(alert) for alert in self.alerts.values()],
            "last_alert_times": {
                k: v.isoformat() for k, v in self.last_alert_times.items()
            },
        }

        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, "w") as f:
            json.dump(config, f, indent=2, default=str)

    def check_and_alert(
        self, condition: str, context: Dict[str, Any]
    ) -> Optional[Alert]:
        """
        Check if an alert should be triggered for the given condition.

        Args:
            condition: The condition that occurred (e.g., "slo_violation")
            context: Additional context data for the alert

        Returns:
            Alert object if triggered, None otherwise
        """
        if condition not in self.rules:
            logger.warning(f"No alert rule found for condition: {condition}")
            return None

        rule = self.rules[condition]
        if not rule.enabled:
            return None

        # Check cooldown period
        now = datetime.now()
        last_alert = self.last_alert_times.get(rule.name)
        if last_alert and (now - last_alert) < timedelta(minutes=rule.cooldown_minutes):
            logger.debug(f"Alert {rule.name} still in cooldown period")
            return None

        # Create alert
        alert_id = f"{condition}_{int(now.timestamp())}"
        title, message = self._generate_alert_content(condition, context)

        alert = Alert(
            id=alert_id,
            rule_name=rule.name,
            condition=condition,
            severity=rule.severity,
            title=title,
            message=message,
            context=context,
            timestamp=now,
        )

        self.alerts[alert.id] = alert
        self.last_alert_times[rule.name] = now

        # Send notifications
        self._send_notifications(alert, rule.channels)

        # Save updated config
        self.save_config()

        logger.warning(f"Alert triggered: {alert.title}")
        return alert

    def _generate_alert_content(
        self, condition: str, context: Dict[str, Any]
    ) -> tuple[str, str]:
        """Generate alert title and message based on condition and context."""

        if condition == "slo_violation":
            versions = context.get("violating_versions", [])
            title = f"SLO Violation Alert: {len(versions)} version(s) " f"failing SLOs"
            message = (
                "The following versions are violating Service Level " "Objectives:\n"
            )
            for version in versions:
                message += f"• {version}\n"
            message += "\nTraffic redistribution may be required."

        elif condition == "health_degraded":
            title = "System Health Degraded"
            message = (
                f"System health has changed to: "
                f"{context.get('health_status', 'unknown')}\n"
            )
            message += f"Active versions: " f"{context.get('active_versions', 0)}\n"
            message += f"Total versions: {context.get('total_versions', 0)}"

        elif condition == "traffic_optimization":
            changes = context.get("changes", {})
            title = "Traffic Optimization Executed"
            message = (
                "Traffic weights have been optimized based on " "performance metrics.\n"
            )
            message += "Changes:\n"
            for version, change in changes.items():
                old_w = change.get("old_weight", 0)
                new_w = change.get("new_weight", 0)
                message += f"• {version}: {old_w:.1f} → {new_w:.1f}\n"

        elif condition == "model_performance":
            title = "Model Performance Alert"
            message = "Model performance issue detected:\n"
            message += f"Version: {context.get('version', 'unknown')}\n"
            message += f"Issue: {context.get('issue', 'unknown')}"

        else:
            title = f"Alert: {condition.replace('_', ' ').title()}"
            message = f"An alert has been triggered for condition: " f"{condition}\n"
            message += f"Context: {json.dumps(context, indent=2)}"

        return title, message

    def _send_notifications(self, alert: Alert, channels: List[str]):
        """Send alert notifications through configured channels."""
        for channel in channels:
            try:
                if channel == "email":
                    self._send_email_alert(alert)
                elif channel == "slack":
                    self._send_slack_alert(alert)
                elif channel == "webhook":
                    self._send_webhook_alert(alert)
            except Exception as e:
                logger.error(f"Failed to send {channel} notification: {e}")

    def _send_email_alert(self, alert: Alert):
        """Send alert via email."""
        if not all([self.smtp_username, self.smtp_password, self.alert_email_to]):
            logger.warning("Email configuration incomplete, " "skipping email alert")
            return

        try:
            msg = MIMEMultipart()
            msg["From"] = self.alert_email_from
            msg["To"] = ", ".join(self.alert_email_to)
            msg["Subject"] = f"[{alert.severity.upper()}] {alert.title}"

            body = f"""
🚨 Trusted News Service Alert

Severity: {alert.severity.upper()}
Time: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

{alert.message}

Alert ID: {alert.id}
Rule: {alert.rule_name}

This is an automated alert from the Trusted News Service MLOps platform.
Please investigate and take appropriate action.

---
Trusted News Service Monitoring System
            """.strip()

            msg.attach(MIMEText(body, "plain"))

            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            text = msg.as_string()
            server.sendmail(self.alert_email_from, self.alert_email_to, text)
            server.quit()

            logger.info(
                f"Email alert sent to {len(self.alert_email_to)} " f"recipients"
            )

        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")

    def _send_slack_alert(self, alert: Alert):
        """Send alert via Slack webhook."""
        if not self.slack_webhook_url:
            logger.warning("Slack webhook URL not configured, " "skipping Slack alert")
            return

        try:
            # Simple text format for Slack (more reliable)
            severity_emoji = {
                "low": "ℹ️",
                "medium": "⚠️",
                "high": "🚨",
                "critical": "🔴",
            }

            emoji = severity_emoji.get(alert.severity, "⚠️")
            message = f"{emoji} **{alert.title}**\n\n{alert.message}\n\n*Severity:* {alert.severity.upper()}\n*Rule:* {alert.rule_name}\n*Time:* {alert.timestamp.strftime('%H:%M:%S')}\n*Alert ID:* {alert.id}"

            payload = {
                "text": message,
                "username": "Trusted News Service Alert",
                "icon_emoji": ":warning:",
            }

            response = requests.post(self.slack_webhook_url, json=payload)
            response.raise_for_status()

            logger.info("Slack alert sent successfully")

        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")

    def _send_webhook_alert(self, alert: Alert):
        """Send alert via webhook."""
        if not self.webhook_url:
            logger.warning("Webhook URL not configured, " "skipping webhook alert")
            return

        try:
            payload = {
                "alert_id": alert.id,
                "rule_name": alert.rule_name,
                "severity": alert.severity,
                "title": alert.title,
                "message": alert.message,
                "context": alert.context,
                "timestamp": alert.timestamp.isoformat(),
                "resolved": alert.resolved,
            }

            response = requests.post(self.webhook_url, json=payload)
            response.raise_for_status()

            logger.info("Webhook alert sent successfully")

        except Exception as e:
            logger.error(f"Failed to send webhook alert: {e}")

    def resolve_alert(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        if alert_id not in self.alerts:
            return False

        self.alerts[alert_id].resolved = True
        self.alerts[alert_id].resolved_at = datetime.now()
        self.save_config()

        logger.info(f"Alert {alert_id} marked as resolved")
        return True

    def get_active_alerts(self) -> List[Alert]:
        """Get all active (unresolved) alerts."""
        return [alert for alert in self.alerts.values() if not alert.resolved]

    def get_alert_history(self, limit: int = 50) -> List[Alert]:
        """Get alert history, most recent first."""
        sorted_alerts = sorted(
            self.alerts.values(), key=lambda x: x.timestamp, reverse=True
        )
        return sorted_alerts[:limit]

    def update_rule(self, rule_name: str, updates: Dict[str, Any]) -> bool:
        """Update an alert rule configuration."""
        if rule_name not in self.rules:
            return False

        rule = self.rules[rule_name]
        for key, value in updates.items():
            if hasattr(rule, key):
                setattr(rule, key, value)

        self.save_config()
        logger.info(f"Alert rule {rule_name} updated")
        return True


# Global alert manager instance
alert_manager = AlertManager()
