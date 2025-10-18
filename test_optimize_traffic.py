#!/usr/bin/env python3
"""
Test script for the optimize-traffic endpoint functionality.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from serving.traffic_controller import TrafficController, VersionConfig


def test_optimize_traffic():
    """Test the optimize_traffic_weights method."""

    # Create a traffic controller with some test versions
    controller = TrafficController()

    # Add test versions with different performance metrics
    controller.add_version(
        VersionConfig(
            version_id="v1.0",
            model_path="models/v1.pkl",
            weight=50.0,
            enabled=True,
            slo_threshold=0.95,
            latency_threshold_ms=100.0,
            description="Version 1.0",
        )
    )

    controller.add_version(
        VersionConfig(
            version_id="v2.0",
            model_path="models/v2.pkl",
            weight=30.0,
            enabled=True,
            slo_threshold=0.95,
            latency_threshold_ms=100.0,
            description="Version 2.0",
        )
    )

    controller.add_version(
        VersionConfig(
            version_id="v3.0",
            model_path="models/v3.pkl",
            weight=20.0,
            enabled=True,
            slo_threshold=0.95,
            latency_threshold_ms=100.0,
            description="Version 3.0",
        )
    )

    # Simulate some metrics for each version
    # v1.0: Good performance
    controller.metrics["v1.0"].update_metrics(
        accuracy=0.92, latency_ms=80, error_rate=0.02, request_count=100
    )

    # v2.0: Better performance
    controller.metrics["v2.0"].update_metrics(
        accuracy=0.96, latency_ms=60, error_rate=0.01, request_count=100
    )

    # v3.0: Poor performance
    controller.metrics["v3.0"].update_metrics(
        accuracy=0.85, latency_ms=120, error_rate=0.05, request_count=100
    )

    print("Before optimization:")
    for vid, config in controller.versions.items():
        print(f"  {vid}: weight={config.weight:.1f}")

    # Run optimization
    result = controller.optimize_traffic_weights()

    print("\nOptimization result:")
    print(f"  Optimized: {result['optimized']}")
    print(f"  Changes: {result['changes']}")

    print("\nAfter optimization:")
    for vid, config in controller.versions.items():
        print(f"  {vid}: weight={config.weight:.1f}")

    # Verify that better performing versions got higher weights
    v1_weight = controller.versions["v1.0"].weight
    v2_weight = controller.versions["v2.0"].weight
    v3_weight = controller.versions["v3.0"].weight

    assert v2_weight > v1_weight, "v2.0 should have higher weight than v1.0"
    assert v1_weight > v3_weight, "v1.0 should have higher weight than v3.0"

    print("\n✅ Test passed: Traffic optimization works correctly!")


if __name__ == "__main__":
    test_optimize_traffic()
