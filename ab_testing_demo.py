#!/usr/bin/env python3
"""
Real-World A/B Testing Demo for Trusted News Service

This script demonstrates a complete A/B testing workflow:
1. Create an experiment comparing model versions
2. Generate realistic traffic patterns
3. Monitor results in real-time
4. Make data-driven deployment decisions
"""

import requests
import json
import time
import random
from datetime import datetime

# Server configuration
BASE_URL = "http://127.0.0.1:8001"


def create_experiment():
    """Create a realistic A/B experiment."""
    print("🚀 Creating A/B Experiment: Model Performance Comparison")
    print("-" * 60)

    experiment_data = {
        "name": "Model v2.0 Accuracy & Latency Test",
        "description": "Comparing v2.0 model improvements in accuracy and response time",
        "control_version": "v1.0",
        "test_versions": ["v2.0"],
        "traffic_percentage": 0.15,  # 15% of traffic for safety
        "target_sample_size": 200,  # Realistic sample size
        "primary_metric": "accuracy",
    }

    print(f"📊 Experiment Details:")
    print(f"   Name: {experiment_data['name']}")
    print(f"   Control: {experiment_data['control_version']}")
    print(f"   Test: {experiment_data['test_versions']}")
    print(f"   Traffic: {experiment_data['traffic_percentage']*100}%")
    print(f"   Target Sample: {experiment_data['target_sample_size']}")
    print(f"   Primary Metric: {experiment_data['primary_metric']}")
    print()

    try:
        response = requests.post(f"{BASE_URL}/experiments", json=experiment_data)
        if response.status_code == 200:
            result = response.json()
            experiment_id = result["experiment_id"]
            print(f"✅ Experiment created successfully!")
            print(f"   Experiment ID: {experiment_id}")
            return experiment_id
        else:
            print(f"❌ Failed to create experiment: {response.status_code}")
            print(f"   Response: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error creating experiment: {e}")
        return None


def start_experiment(experiment_id):
    """Start the A/B experiment."""
    print(f"▶️  Starting Experiment {experiment_id}")
    print("-" * 40)

    try:
        response = requests.post(f"{BASE_URL}/experiments/{experiment_id}/start")
        if response.status_code == 200:
            print("✅ Experiment started successfully!")
            print(f"   Traffic routing is now active for {experiment_id}")
            return True
        else:
            print(f"❌ Failed to start experiment: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error starting experiment: {e}")
        return False


def generate_realistic_traffic(experiment_id, duration_minutes=3):
    """Generate realistic news classification traffic."""
    print("🚦 Generating Realistic Traffic Patterns")
    print("-" * 50)
    print(f"   Duration: {duration_minutes} minutes")
    print("   Simulating real user behavior patterns...")

    # Realistic news content samples
    news_samples = [
        {
            "title": "BREAKING: Major Scientific Breakthrough in Quantum Computing",
            "content": "Scientists at leading research institutions have announced a revolutionary breakthrough in quantum computing technology that could transform the field of artificial intelligence and cryptography. The new quantum processor demonstrates unprecedented stability and error correction capabilities.",
        },
        {
            "title": "Sports: Championship Victory in Overtime Thriller",
            "content": "In a dramatic overtime finish, the local basketball team secured their first championship title in 15 years. The game-winning shot came with just 2.3 seconds remaining, sending fans into a frenzy of celebration.",
        },
        {
            "title": "Politics: New Economic Policy Package Unveiled",
            "content": "The government today announced a comprehensive economic reform package aimed at stimulating growth and reducing inflation. The $2.3 trillion initiative includes tax incentives for businesses and infrastructure investments.",
        },
        {
            "title": "Technology: AI Model Shows Human-Level Performance",
            "content": "A new artificial intelligence model has achieved human-level performance on complex reasoning tasks, marking a significant milestone in AI development. The model demonstrates advanced capabilities in logical reasoning and problem-solving.",
        },
        {
            "title": "Health: Promising New Treatment for Chronic Disease",
            "content": "Medical researchers have developed a promising new treatment approach for a common chronic disease, showing significant improvement in patient outcomes during clinical trials. The treatment combines traditional medicine with cutting-edge biotechnology.",
        },
        {
            "title": "Business: Tech Giant Reports Record Quarterly Profits",
            "content": "Leading technology company reports record quarterly profits driven by strong demand for cloud services and artificial intelligence products. Revenue growth exceeded analyst expectations by 15%.",
        },
        {
            "title": "Environment: Climate Change Mitigation Efforts Intensify",
            "content": "World leaders and environmental organizations are intensifying efforts to combat climate change, with new initiatives focusing on renewable energy transition and carbon emission reductions.",
        },
        {
            "title": "Entertainment: Blockbuster Movie Breaks Box Office Records",
            "content": "The latest blockbuster movie has shattered box office records in its opening weekend, becoming the highest-grossing film of the year. The film's innovative storytelling and visual effects have captivated audiences worldwide.",
        },
    ]

    start_time = time.time()
    end_time = start_time + (duration_minutes * 60)
    request_count = 0

    print(f"   Started at: {datetime.now().strftime('%H:%M:%S')}")
    print("   Monitoring experiment progress...")

    while time.time() < end_time:
        # Simulate realistic traffic patterns
        # Higher traffic during peak hours, lower during off-peak
        current_hour = datetime.now().hour
        if 9 <= current_hour <= 17:  # Business hours - higher traffic
            traffic_multiplier = random.uniform(1.5, 2.5)
        elif 18 <= current_hour <= 22:  # Evening - moderate traffic
            traffic_multiplier = random.uniform(1.0, 2.0)
        else:  # Night/off-hours - lower traffic
            traffic_multiplier = random.uniform(0.3, 0.8)

        # Generate 2-5 requests per second based on traffic
        requests_per_second = int(random.uniform(2, 5) * traffic_multiplier)

        for _ in range(requests_per_second):
            request_data = random.choice(news_samples)

            try:
                response = requests.post(
                    f"{BASE_URL}/predict", json=request_data, timeout=5
                )
                request_count += 1

                if response.status_code == 200:
                    result = response.json()
                    # Only print every 10th request to avoid spam
                    if request_count % 10 == 0:
                        print(
                            f"   📊 Request {request_count}: {result['category']} "
                            f"(conf: {result['confidence']:.2f}, ver: {result['version']})"
                        )
                else:
                    print(f"   ❌ Request {request_count}: HTTP {response.status_code}")

            except Exception as e:
                print(f"   ⚠️  Request {request_count}: Error - {str(e)[:50]}...")

            # Small delay between requests
            time.sleep(random.uniform(0.1, 0.3))

        # Check experiment progress every 30 seconds
        if int(time.time() - start_time) % 30 == 0:
            check_experiment_progress(experiment_id)

        # Brief pause between batches
        time.sleep(0.5)

    print(f"\n✅ Traffic generation completed!")
    print(f"   Total requests sent: {request_count}")
    print(f"   Duration: {duration_minutes} minutes")
    print(".1f")
    return request_count


def check_experiment_progress(experiment_id):
    """Check and display current experiment progress."""
    try:
        response = requests.get(f"{BASE_URL}/experiments/{experiment_id}")
        if response.status_code == 200:
            results = response.json()
            exp = results["experiment"]
            metrics = results["metrics"]

            print(f"\n📈 Experiment Progress Update:")
            print(f"   Status: {exp['status']}")
            print(f"   Participants: {results['total_participants']}")
            print("   Variant Performance:")
            for variant_name, variant_metrics in metrics.items():
                impressions = variant_metrics["impressions"]
                accuracy = variant_metrics["accuracy"]
                conversions = variant_metrics["conversions"]
                conv_rate = variant_metrics["conversion_rate"]
                print(
                    f"     {variant_name}: {impressions} req, "
                    f"acc: {accuracy:.3f}, conv: {conv_rate:.1%}"
                )

            if exp["winner"]:
                print(f"   🏆 Winner: {exp['winner']}")

            return results
        else:
            print(f"   ⚠️  Could not fetch experiment status")
            return None
    except Exception as e:
        print(f"   ⚠️  Error checking progress: {e}")
        return None


def analyze_results(experiment_id):
    """Analyze final experiment results and provide recommendations."""
    print("\n🔬 Final Experiment Analysis")
    print("=" * 50)

    try:
        response = requests.get(f"{BASE_URL}/experiments/{experiment_id}")
        if response.status_code == 200:
            results = response.json()
            exp = results["experiment"]
            metrics = results["metrics"]

            print(f"Experiment: {exp['name']}")
            print(f"Status: {exp['status']}")
            print(f"Duration: Started {exp['start_time'] or 'Not started'}")
            if exp["end_time"]:
                print(f"          Ended {exp['end_time']}")
            print(f"Total Participants: {results['total_participants']}")
            print()

            # Detailed metrics analysis
            print("📊 Detailed Metrics Analysis:")
            print("-" * 30)

            control_metrics = metrics.get("control", {})
            test_metrics = {}
            for name, m in metrics.items():
                if name != "control":
                    test_metrics[name] = m

            if control_metrics and test_metrics:
                print("Control Group (v1.0):")
                print(f"  Impressions: {control_metrics['impressions']}")
                print(f"  Accuracy: {control_metrics['accuracy']:.4f}")
                print(f"  Conversions: {control_metrics['conversions']}")
                print(f"  Conversion Rate: {control_metrics['conversion_rate']:.2%}")
                print(f"  Avg Latency: {control_metrics['latency']:.4f}s")
                print(f"  Error Rate: {control_metrics['error_rate']:.2%}")
                print()

                for variant_name, variant_metrics in test_metrics.items():
                    print(f"Test Group ({variant_name}):")
                    print(f"  Impressions: {variant_metrics['impressions']}")
                    print(f"  Accuracy: {variant_metrics['accuracy']:.4f}")
                    print(f"  Conversions: {variant_metrics['conversions']}")
                    print(
                        f"  Conversion Rate: {variant_metrics['conversion_rate']:.2%}"
                    )
                    print(f"  Avg Latency: {variant_metrics['latency']:.4f}s")
                    print(f"  Error Rate: {variant_metrics['error_rate']:.2%}")
                    print()

                    # Calculate improvements
                    acc_improvement = (
                        variant_metrics["accuracy"] - control_metrics["accuracy"]
                    )
                    lat_change = variant_metrics["latency"] - control_metrics["latency"]

                    print("Performance Comparison:")
                    print(f"  Accuracy Δ: {acc_improvement:+.4f}")
                    print(f"  Latency Δ: {lat_change:+.4f}s")
                    print()

            # Statistical significance
            if exp["winner"]:
                print(f"🏆 STATISTICAL WINNER: {exp['winner']}")
                print("   This variant showed statistically significant improvement!")
                print()
                print("📋 Deployment Recommendation:")
                print("   ✅ SAFE TO DEPLOY - Statistical significance achieved")
                print(
                    f"   🎯 Deploy {exp['winner']} to replace {exp['control_version']}"
                )
                print("   📈 Expected improvement in primary metric")
            elif exp["status"] == "completed":
                print("🤔 NO CLEAR WINNER")
                print("   No variant achieved statistical significance")
                print()
                print("📋 Deployment Recommendation:")
                print("   ⏳ CONSIDER EXTENDING EXPERIMENT")
                print("   📊 Increase sample size for more statistical power")
                print("   🔍 Investigate why no significant difference was found")
            else:
                print("⏳ EXPERIMENT STILL RUNNING")
                print("   Continue monitoring for statistical significance")

        else:
            print(f"❌ Failed to fetch final results: {response.status_code}")

    except Exception as e:
        print(f"❌ Error analyzing results: {e}")


def stop_experiment(experiment_id):
    """Stop the A/B experiment."""
    print(f"\n⏹️  Stopping Experiment {experiment_id}")
    print("-" * 40)

    try:
        response = requests.post(f"{BASE_URL}/experiments/{experiment_id}/stop")
        if response.status_code == 200:
            print("✅ Experiment stopped successfully!")
            return True
        else:
            print(f"❌ Failed to stop experiment: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error stopping experiment: {e}")
        return False


def main():
    """Run the complete A/B testing workflow."""
    print("🎯 TRUSTED NEWS SERVICE - A/B TESTING WORKFLOW")
    print("=" * 60)
    print("This demo will walk through a complete A/B testing scenario:")
    print("1. Create experiment comparing model versions")
    print("2. Generate realistic traffic patterns")
    print("3. Monitor results in real-time")
    print("4. Make data-driven deployment decisions")
    print("=" * 60)

    # Step 1: Create experiment
    experiment_id = create_experiment()
    if not experiment_id:
        print("❌ Cannot proceed without experiment. Exiting.")
        return

    # Step 2: Start experiment
    if not start_experiment(experiment_id):
        print("❌ Cannot proceed without starting experiment. Exiting.")
        return

    print("\n⏳ Waiting 10 seconds for experiment to initialize...")
    time.sleep(10)

    # Step 3: Generate traffic
    traffic_count = generate_realistic_traffic(experiment_id, duration_minutes=2)

    # Step 4: Analyze results
    analyze_results(experiment_id)

    # Step 5: Stop experiment
    stop_experiment(experiment_id)

    print("\n🎉 A/B Testing Workflow Complete!")
    print("=" * 60)
    print(f"📊 Total traffic generated: {traffic_count} requests")
    print("🔬 Statistical analysis completed")
    print("📋 Deployment recommendations provided")
    print("\n💡 Next Steps:")
    print("   • Review the analysis above")
    print("   • Deploy winner if statistical significance achieved")
    print("   • Consider running follow-up experiments")
    print("   • Monitor production metrics after deployment")


if __name__ == "__main__":
    main()
