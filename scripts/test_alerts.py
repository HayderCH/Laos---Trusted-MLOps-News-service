#!/usr/bin/env python3
"""
Test script for the alerting system configuration.
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add src to path
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))


def test_alert_config():
    """Test alert configuration loading."""
    print("🧪 Testing Alert System Configuration")
    print("=" * 50)

    # Test environment variables
    print("\n📧 Email Configuration:")
    email_vars = [
        "ALERT_EMAIL_FROM",
        "ALERT_EMAIL_TO",
        "ALERT_SMTP_SERVER",
        "ALERT_SMTP_PORT",
        "ALERT_SMTP_USERNAME",
    ]

    for var in email_vars:
        value = os.getenv(var, "Not set")
        if "PASSWORD" in var:
            value = "***" if value != "Not set" else value
        print(f"  {var}: {value}")

    print("\n💬 Slack Configuration:")
    slack_url = os.getenv("ALERT_SLACK_WEBHOOK_URL", "Not set")
    if slack_url != "Not set":
        print(f"  Webhook URL: {slack_url[:50]}...")
    else:
        print(f"  Webhook URL: {slack_url}")

    # Test alert manager import
    try:
        from serving.alert_manager import alert_manager

        print("\n✅ Alert manager imported successfully!")
        print(f"📊 Alert rules loaded: {len(alert_manager.rules)}")
        print(f"📋 Alert history: {len(alert_manager.alerts)}")

        # Test alert triggering
        print("\n🚨 Testing alert triggering...")
        alert = alert_manager.check_and_alert(
            "test_alert", {"message": "Test alert from configuration setup"}
        )

        if alert:
            print(f"✅ Test alert created: {alert.id}")
            print(f"   Severity: {alert.severity}")
            print(f"   Message: {alert.message}")
        else:
            print("⚠️  No alert triggered (cooldown or rule conditions)")

    except ImportError as e:
        print(f"❌ Error importing alert manager: {e}")
        return False
    except Exception as e:
        print(f"❌ Error testing alerts: {e}")
        return False

    print("\n🎉 Alert system configuration test completed!")
    return True


if __name__ == "__main__":
    test_alert_config()
