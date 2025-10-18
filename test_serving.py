#!/usr/bin/env python3
"""
Test script for multi-version model serving with traffic control.

Tests the integration of version manager, traffic controller, and FastAPI app.
"""

import requests
import time
from typing import Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ServingTester:
    """Test class for multi-version serving functionality."""

    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url

    def test_health_check(self) -> Dict[str, Any]:
        """Test the health check endpoint."""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Health check failed: %s", e)
            return {"error": str(e)}

    def test_prediction(self, title: str, content: str) -> Dict[str, Any]:
        """Test the prediction endpoint."""
        try:
            payload = {"title": title, "content": content}
            response = requests.post(
                f"{self.base_url}/predict",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=10,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Prediction failed: %s", e)
            return {"error": str(e)}

    def test_versions_info(self) -> Dict[str, Any]:
        """Test the versions info endpoint."""
        try:
            response = requests.get(f"{self.base_url}/versions", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Versions info failed: %s", e)
            return {"error": str(e)}

    def test_traffic_stats(self) -> Dict[str, Any]:
        """Test the traffic stats endpoint."""
        try:
            response = requests.get(f"{self.base_url}/traffic-stats", timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error("Traffic stats failed: %s", e)
            return {"error": str(e)}

    def run_comprehensive_test(self):
        """Run comprehensive tests for the serving system."""
        logger.info("Starting comprehensive serving tests...")

        # Test 1: Health check
        logger.info("Testing health check...")
        health = self.test_health_check()
        logger.info("Health status: %s", health)

        if "error" in health:
            logger.error("Health check failed, aborting tests")
            return

        # Test 2: Versions info
        logger.info("Testing versions info...")
        versions = self.test_versions_info()
        logger.info("Available versions: %s", versions)

        # Test 3: Traffic stats
        logger.info("Testing traffic stats...")
        stats = self.test_traffic_stats()
        logger.info("Traffic stats: %s", stats)

        # Test 4: Multiple predictions
        logger.info("Testing predictions...")
        test_cases = [
            {
                "title": "Technology Breakthrough",
                "content": "Scientists announce major AI advancement "
                "in quantum computing",
            },
            {
                "title": "Sports Update",
                "content": "Local team wins championship in dramatic "
                "overtime finish",
            },
            {
                "title": "Financial News",
                "content": "Stock market reaches new highs amid " "economic recovery",
            },
        ]

        for i, test_case in enumerate(test_cases):
            logger.info("Prediction test %d: %s", i + 1, test_case["title"])
            result = self.test_prediction(test_case["title"], test_case["content"])
            logger.info("Result: %s", result)

            # Small delay between requests
            time.sleep(0.1)

        # Test 5: Traffic distribution (run multiple requests)
        logger.info("Testing traffic distribution...")
        traffic_results = []
        for i in range(20):
            result = self.test_prediction("Test", f"Content {i}")
            if "category" in result:
                traffic_results.append(result)
            time.sleep(0.05)

        # Analyze traffic distribution
        version_counts = {}
        for result in traffic_results:
            version = result.get("version", "unknown")
            version_counts[version] = version_counts.get(version, 0) + 1

        logger.info("Traffic distribution: %s", version_counts)

        logger.info("Comprehensive tests completed!")


def main():
    """Main test function."""
    tester = ServingTester()

    # Run comprehensive tests
    tester.run_comprehensive_test()


if __name__ == "__main__":
    main()
