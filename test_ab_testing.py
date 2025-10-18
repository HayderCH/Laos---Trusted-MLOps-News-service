#!/usr/bin/env python3
"""
Test script for A/B Testing Framework.

Demonstrates creating, running, and analyzing A/B experiments.
"""

import requests
import json
import time
import random

# Server configuration
BASE_URL = "http://127.0.0.1:8001"

def test_ab_testing():
    """Test the A/B testing framework end-to-end."""

    print("🚀 Testing A/B Testing Framework")
    print("=" * 50)

    # Test 1: Create an experiment
    print("\n📝 Test 1: Creating A/B Experiment")
    experiment_data = {
        "name": "Model Accuracy Test",
        "description": "Testing new model version for improved accuracy",
        "control_version": "v1.0",
        "test_versions": ["v2.0"],
        "traffic_percentage": 0.2,  # 20% of traffic
        "target_sample_size": 50,   # Small sample for demo
        "primary_metric": "accuracy"
    }

    try:
        response = requests.post(f"{BASE_URL}/experiments", json=experiment_data)
        if response.status_code == 200:
            result = response.json()
            experiment_id = result["experiment_id"]
            print(f"✅ Experiment created: {experiment_id}")
        else:
            print(f"❌ Failed to create experiment: {response.text}")
            return
    except Exception as e:
        print(f"❌ Error creating experiment: {e}")
        return

    # Test 2: List experiments
    print("\n📋 Test 2: Listing Experiments")
    try:
        response = requests.get(f"{BASE_URL}/experiments")
        if response.status_code == 200:
            experiments = response.json()
            print(f"✅ Found {len(experiments)} experiments")
            for exp in experiments:
                print(f"  - {exp['name']} ({exp['status']})")
        else:
            print(f"❌ Failed to list experiments: {response.text}")
    except Exception as e:
        print(f"❌ Error listing experiments: {e}")

    # Test 3: Start the experiment
    print(f"\n▶️  Test 3: Starting Experiment {experiment_id}")
    try:
        response = requests.post(f"{BASE_URL}/experiments/{experiment_id}/start")
        if response.status_code == 200:
            print("✅ Experiment started successfully")
        else:
            print(f"❌ Failed to start experiment: {response.text}")
    except Exception as e:
        print(f"❌ Error starting experiment: {e}")

    # Test 4: Generate traffic to populate experiment data
    print("\n🚦 Test 4: Generating Traffic for Experiment")
    print("   Sending prediction requests to populate A/B test data...")

    sample_requests = [
        {
            "title": "Breaking: Major Scientific Discovery",
            "content": "Scientists announce breakthrough in quantum computing that could revolutionize technology."
        },
        {
            "title": "Sports: Championship Victory",
            "content": "Local team wins championship in dramatic overtime finish."
        },
        {
            "title": "Politics: New Policy Announced",
            "content": "Government unveils comprehensive economic reform package."
        },
        {
            "title": "Technology: AI Advances",
            "content": "New artificial intelligence model shows remarkable performance improvements."
        },
        {
            "title": "Health: Medical Breakthrough",
            "content": "Researchers develop promising new treatment for chronic disease."
        }
    ]

    for i in range(30):  # Send 30 requests
        request_data = random.choice(sample_requests)
        try:
            response = requests.post(f"{BASE_URL}/predict", json=request_data)
            if response.status_code == 200:
                result = response.json()
                print(f"   Request {i+1}: {result['category']} "
                      f"(confidence: {result['confidence']:.2f}, "
                      f"version: {result['version']})")
            else:
                print(f"   Request {i+1}: Failed ({response.status_code})")
        except Exception as e:
            print(f"   Request {i+1}: Error - {e}")

        time.sleep(0.1)  # Small delay between requests

    # Test 5: Check experiment results
    print(f"\n📊 Test 5: Checking Experiment Results")
    try:
        response = requests.get(f"{BASE_URL}/experiments/{experiment_id}")
        if response.status_code == 200:
            results = response.json()
            print("✅ Experiment results retrieved")
            print(f"   Status: {results['experiment']['status']}")
            print(f"   Total participants: {results['total_participants']}")
            print("   Variant metrics:"
            for variant_name, metrics in results['metrics'].items():
                print(f"     {variant_name}: {metrics['impressions']} impressions, "
                      f"accuracy: {metrics['accuracy']:.3f}")
        else:
            print(f"❌ Failed to get experiment results: {response.text}")
    except Exception as e:
        print(f"❌ Error getting experiment results: {e}")

    # Test 6: Stop the experiment
    print(f"\n⏹️  Test 6: Stopping Experiment {experiment_id}")
    try:
        response = requests.post(f"{BASE_URL}/experiments/{experiment_id}/stop")
        if response.status_code == 200:
            print("✅ Experiment stopped successfully")
        else:
            print(f"❌ Failed to stop experiment: {response.text}")
    except Exception as e:
        print(f"❌ Error stopping experiment: {e}")

    print("\n🎉 A/B Testing Framework Test Complete!")
    print("=" * 50)

if __name__ == "__main__":
    test_ab_testing()