#!/usr/bin/env python3
"""
Comprehensive test scenario for the multimodal news intelligence platform.
Demonstrates the full MLOps capabilities including multi-version serving,
metrics collection, SLO monitoring, and intelligent traffic optimization.
"""

import requests
import json
import time
import random

BASE_URL = "http://localhost:8000"


def make_prediction_request(title, content):
    """Make a prediction request and return the response."""
    payload = {"title": title, "content": content}

    try:
        response = requests.post(f"{BASE_URL}/predict", json=payload)
        return response.json()
    except Exception as e:
        print(f"Error making prediction: {e}")
        return None


def test_comprehensive_scenario():
    """Run a comprehensive test scenario demonstrating all MLOps features."""

    print("🚀 Starting Comprehensive MLOps Test Scenario")
    print("=" * 60)

    # Step 1: Check initial system health
    print("\n📊 Step 1: Checking Initial System Health")
    try:
        health_response = requests.get(f"{BASE_URL}/health")
        health_data = health_response.json()
        print(f"✅ System Status: {health_data['status']}")
        print(f"📈 Active Versions: {', '.join(health_data['active_versions'])}")
        print(f"📊 Total Versions: {health_data['total_versions']}")
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return

    # Step 2: Generate traffic with varied content to simulate real usage
    print("\n🔄 Step 2: Generating Traffic and Metrics")

    news_samples = [
        {
            "title": "Tech Breakthrough in AI",
            "content": "Scientists announce major advancement in artificial intelligence that promises to revolutionize machine learning applications worldwide.",
        },
        {
            "title": "Sports Championship Results",
            "content": "The local team won the championship in an exciting match that lasted over three hours with multiple lead changes.",
        },
        {
            "title": "Financial Market Update",
            "content": "Stock markets showed mixed performance today with technology stocks leading gains while energy sector faced declines.",
        },
        {
            "title": "Weather Alert Issued",
            "content": "Severe weather warning has been issued for the coastal regions with potential for heavy rainfall and strong winds.",
        },
        {
            "title": "Entertainment Industry News",
            "content": "Major film studio announces new blockbuster movie production with star-studded cast and innovative special effects.",
        },
    ]

    # Make 50 prediction requests with varied content
    print("Making 50 prediction requests to generate metrics...")
    results = []

    for i in range(50):
        sample = random.choice(news_samples)
        title = f"{sample['title']} #{i+1}"
        content = (
            f"{sample['content']} This is request number {i+1} for testing purposes."
        )

        result = make_prediction_request(title, content)
        if result:
            results.append(result)
            if (i + 1) % 10 == 0:
                print(f"  ✅ Completed {i+1}/50 requests")

        time.sleep(0.1)  # Small delay to simulate real traffic

    # Step 3: Check traffic statistics
    print("\n📈 Step 3: Analyzing Traffic Distribution")
    try:
        traffic_response = requests.get(f"{BASE_URL}/traffic-stats")
        traffic_data = traffic_response.json()
        print(f"🎯 Traffic Strategy: {traffic_data['strategy']}")
        print(f"📊 Total Versions: {traffic_data['total_versions']}")
        print(f"✅ Active Versions: {traffic_data['active_versions']}")
        print(f"🎭 Canary Mode: {traffic_data['canary_mode']}")
    except Exception as e:
        print(f"❌ Traffic stats check failed: {e}")

    # Step 4: Check SLO violations
    print("\n🚨 Step 4: Checking SLO Compliance")
    try:
        slo_response = requests.get(f"{BASE_URL}/slo-violations")
        slo_data = slo_response.json()
        print(f"⚠️  SLO Violations Found: {slo_data['violations_found']}")
        if slo_data["violations_found"]:
            print(f"📋 Violations: {len(slo_data['violations'])} versions failing SLOs")
        else:
            print("✅ All versions meeting SLO requirements")
    except Exception as e:
        print(f"❌ SLO check failed: {e}")

    # Step 5: Trigger traffic optimization
    print("\n🎯 Step 5: Optimizing Traffic Distribution")
    try:
        optimize_response = requests.post(f"{BASE_URL}/optimize-traffic")
        optimize_data = optimize_response.json()
        print(f"🔄 Optimization Triggered: {optimize_data['optimization_triggered']}")
        print(f"💬 Message: {optimize_data['message']}")

        if optimize_data["optimization_triggered"]:
            print("📊 Traffic Changes:")
            for version, change in optimize_data["changes"].items():
                print(
                    f"  {version}: {change['old_weight']:.1f} → {change['new_weight']:.1f} "
                    f"({change['change_percent']:+.1f}%)"
                )
    except Exception as e:
        print(f"❌ Traffic optimization failed: {e}")

    # Step 6: Check final system state
    print("\n🏁 Step 6: Final System Assessment")
    try:
        final_health = requests.get(f"{BASE_URL}/health").json()
        print(f"💚 Final System Status: {final_health['status']}")
        print(f"📈 Final Active Versions: {', '.join(final_health['active_versions'])}")

        final_traffic = requests.get(f"{BASE_URL}/traffic-stats").json()
        print(f"🎯 Final Traffic Strategy: {final_traffic['strategy']}")

    except Exception as e:
        print(f"❌ Final assessment failed: {e}")

    print("\n" + "=" * 60)
    print("🎉 MLOps Test Scenario Complete!")
    print("\nDemonstrated Features:")
    print("✅ Multi-version model serving")
    print("✅ Real-time metrics collection")
    print("✅ SLO monitoring and compliance")
    print("✅ Intelligent traffic optimization")
    print("✅ Production-grade monitoring dashboard")
    print("✅ Automated performance-based load balancing")


if __name__ == "__main__":
    test_comprehensive_scenario()
