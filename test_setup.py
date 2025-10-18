#!/usr/bin/env python3
"""
Test script to verify Trusted News Service is working correctly.
Run this after starting both FastAPI and Streamlit services.
"""

import requests
import time
import sys


def test_api_endpoint(url, description):
    """Test an API endpoint and return success status."""
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            print(f"✅ {description}: OK")
            return True
        else:
            print(f"❌ {description}: HTTP {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ {description}: Connection failed - {e}")
        return False


def test_experiment_creation():
    """Test creating a new experiment via API."""
    try:
        url = "http://localhost:8000/experiments"
        data = {
            "name": "Test Experiment",
            "description": "Automated test experiment",
            "control_version": "v1",
            "test_versions": ["v2"],
            "traffic_percentage": 0.5,
            "target_sample_size": 1000,
            "primary_metric": "accuracy",
        }
        response = requests.post(url, json=data, timeout=5)
        if response.status_code == 200:
            print("✅ Experiment creation: OK")
            return True
        else:
            print(f"❌ Experiment creation: HTTP {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Experiment creation: Connection failed - {e}")
        return False


def main():
    print("🧪 Testing Trusted News Service...")
    print("=" * 50)

    # Test basic endpoints
    tests = [
        ("http://localhost:8000/health", "FastAPI Health Check"),
        ("http://localhost:8000/traffic-stats", "Traffic Statistics"),
        ("http://localhost:8000/experiments", "List Experiments"),
        ("http://localhost:8000/alerts", "System Alerts"),
    ]

    passed = 0
    total = len(tests)

    for url, description in tests:
        if test_api_endpoint(url, description):
            passed += 1
        time.sleep(0.5)  # Small delay between tests

    # Test experiment creation
    if test_experiment_creation():
        passed += 1
    total += 1

    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Service is working correctly.")
        print("\n📱 You can now access:")
        print("   • Streamlit Dashboard: http://localhost:8502")
        print("   • FastAPI API Docs: http://localhost:8000/docs")
        return 0
    else:
        print("⚠️  Some tests failed. Please check that both services")
        print("   are running.")
        print("   • FastAPI should be on http://localhost:8000")
        print("   • Streamlit should be on http://localhost:8502")
        return 1


if __name__ == "__main__":
    sys.exit(main())
