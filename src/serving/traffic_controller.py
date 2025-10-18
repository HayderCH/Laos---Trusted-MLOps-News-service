#!/usr/bin/env python3
"""
Traffic Controller for A/B Testing and Canary Deployments.

Supports:
- Hash-based traffic splitting
- Version-based routing
- Gradual rollout control
- Automated rollback on metrics
"""

import hashlib
import random
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging
import time
from .alert_manager import alert_manager

logger = logging.getLogger(__name__)


class TrafficStrategy(Enum):
    """Traffic distribution strategies."""

    HASH_BASED = "hash_based"
    RANDOM = "random"
    GRADUAL = "gradual"


@dataclass
class VersionConfig:
    """Configuration for a model version."""

    version_id: str
    weight: float  # Traffic percentage (0.0 to 1.0)
    model_path: str
    slo_threshold: float = 0.8  # Minimum accuracy threshold
    latency_threshold_ms: float = 100.0  # Max latency in milliseconds
    enabled: bool = True


@dataclass
class GlobalSLO:
    """Global Service Level Objectives."""

    max_error_rate: float = 0.05  # Maximum error rate (5%)
    latency_p99_threshold_ms: float = 200.0  # P99 latency threshold
    auto_rollback_enabled: bool = True  # Enable automatic rollbacks
    rollback_reduction_percent: float = 0.5  # Reduce traffic by 50%
    min_traffic_percent: float = 0.1  # Min traffic % before disabling


@dataclass
class TrafficMetrics:
    """Metrics for traffic monitoring."""

    version_id: str
    requests: int = 0
    errors: int = 0
    avg_latency: float = 0.0
    accuracy: float = 0.0
    timestamp: float = 0.0
    slo_threshold: float = 0.8
    latency_threshold_ms: float = 100.0

    @property
    def error_rate(self) -> float:
        """Calculate error rate."""
        return self.errors / max(self.requests, 1)

    @property
    def is_healthy(self) -> bool:
        """Check if version meets SLO requirements."""
        if self.requests < 10:  # Need minimum requests for reliable metrics
            return True  # Assume healthy until we have enough data

        accuracy_ok = self.accuracy >= self.slo_threshold
        latency_ok = self.avg_latency <= (
            self.latency_threshold_ms / 1000.0
        )  # Convert to seconds
        error_rate_ok = self.error_rate <= 0.05  # 5% max error rate

        return accuracy_ok and latency_ok and error_rate_ok


class TrafficController:
    """
    Manages traffic distribution across multiple model versions.

    Supports canary deployments, A/B testing, and automated rollback.
    """

    def __init__(self):
        self.versions: Dict[str, VersionConfig] = {}
        self.metrics: Dict[str, TrafficMetrics] = {}
        self.strategy: TrafficStrategy = TrafficStrategy.HASH_BASED
        self.default_version: Optional[str] = None
        self.canary_mode: bool = False
        self.global_slo: GlobalSLO = GlobalSLO()

    def add_version(self, config: VersionConfig):
        """Add a new model version to the traffic pool."""
        self.versions[config.version_id] = config

        # Initialize metrics with SLO thresholds
        self.metrics[config.version_id] = TrafficMetrics(
            version_id=config.version_id,
            slo_threshold=config.slo_threshold,
            latency_threshold_ms=config.latency_threshold_ms,
        )

        logger.info("Added version %s with weight %s", config.version_id, config.weight)

        # Set as default if it's the first version
        if self.default_version is None:
            self.default_version = config.version_id

    def check_slo_violations(self) -> Dict[str, List[str]]:
        """
        Check for SLO violations across all versions.

        Returns a dict mapping version IDs to lists of violation messages.
        """
        violations = {}

        for version_id, config in self.versions.items():
            if not config.enabled:
                continue

            metrics = self.metrics.get(version_id)
            if not metrics or metrics.requests < 10:
                continue  # Skip versions with insufficient data

            version_violations = []

            # Check accuracy SLO
            if metrics.accuracy < metrics.slo_threshold:
                version_violations.append(
                    f"Accuracy SLO violation: {metrics.accuracy:.3f} < "
                    f"{metrics.slo_threshold:.3f}"
                )

            # Check latency SLO
            if metrics.avg_latency > (metrics.latency_threshold_ms / 1000.0):
                version_violations.append(
                    f"Latency SLO violation: {metrics.avg_latency:.3f}s > "
                    f"{metrics.latency_threshold_ms / 1000.0:.3f}s"
                )

            # Check error rate SLO
            if metrics.error_rate > self.global_slo.max_error_rate:
                version_violations.append(
                    f"Error rate SLO violation: {metrics.error_rate:.3f} > "
                    f"{self.global_slo.max_error_rate:.3f}"
                )

            if version_violations:
                violations[version_id] = version_violations
                logger.warning(
                    "Version %s failing SLOs: %s",
                    version_id,
                    "; ".join(version_violations),
                )

        # Trigger alerts for SLO violations
        if violations:
            violating_versions = list(violations.keys())
            alert_manager.check_and_alert(
                "slo_violation",
                {
                    "violating_versions": violating_versions,
                    "violation_details": violations,
                },
            )

        return violations

    def optimize_traffic_weights(self) -> Dict[str, float]:
        """
        Optimize traffic weights based on real-time performance metrics.

        Uses a combination of accuracy, latency, and error rate to determine
        optimal traffic distribution. Better performing versions get more
        traffic.
        """
        if len(self.versions) <= 1:
            return {}  # No optimization needed for single version

        # Calculate performance scores for each version
        performance_scores = {}
        total_score = 0.0

        for version_id, config in self.versions.items():
            if not config.enabled:
                performance_scores[version_id] = 0.0
                continue

            metrics = self.metrics.get(version_id)
            if not metrics or metrics.requests < 10:
                # New or low-traffic versions get neutral score
                performance_scores[version_id] = 0.5
                total_score += 0.5
                continue

            # Calculate composite performance score (0.0 to 1.0)
            # Higher accuracy = higher score
            accuracy_score = min(metrics.accuracy / metrics.slo_threshold, 1.0)

            # Lower latency = higher score (inverse relationship)
            latency_threshold_sec = metrics.latency_threshold_ms / 1000.0
            latency_score = max(0, 1.0 - (metrics.avg_latency / latency_threshold_sec))

            # Lower error rate = higher score
            error_score = max(0, 1.0 - metrics.error_rate)

            # Weighted combination (accuracy most important, then latency,
            # then errors)
            composite_score = (
                (accuracy_score * 0.5) + (latency_score * 0.3) + (error_score * 0.2)
            )

            performance_scores[version_id] = composite_score
            total_score += composite_score

        # Calculate new weights based on performance scores
        new_weights = {}
        if total_score > 0:
            for version_id, score in performance_scores.items():
                new_weights[version_id] = score / total_score
        else:
            # Fallback to equal distribution
            equal_weight = 1.0 / len(self.versions)
            for version_id in self.versions.keys():
                new_weights[version_id] = equal_weight

        # Apply minimum weight constraint
        min_weight = 0.05  # 5% minimum traffic
        enabled_versions = [
            vid for vid, config in self.versions.items() if config.enabled
        ]

        if len(enabled_versions) > 1:
            # Ensure no version gets less than minimum weight
            for version_id in enabled_versions:
                if new_weights[version_id] < min_weight:
                    new_weights[version_id] = min_weight

            # Renormalize after applying minimums
            total_weight = sum(new_weights[vid] for vid in enabled_versions)
            for version_id in enabled_versions:
                new_weights[version_id] = new_weights[version_id] / total_weight

        # Update the actual weights
        weight_changes = {}
        for version_id, new_weight in new_weights.items():
            old_weight = self.versions[version_id].weight
            self.versions[version_id].weight = new_weight
            weight_changes[version_id] = {
                "old_weight": old_weight,
                "new_weight": new_weight,
                "change_percent": (
                    ((new_weight - old_weight) / old_weight * 100)
                    if old_weight > 0
                    else 0
                ),
            }

        logger.info("Traffic weights optimized based on performance metrics")
        for vid, changes in weight_changes.items():
            logger.info(
                f"  {vid}: {changes['old_weight']:.3f} → "
                f"{changes['new_weight']:.3f} "
                f"({changes['change_percent']:+.1f}%)"
            )

        # Trigger alert for traffic optimization
        if weight_changes:
            alert_manager.check_and_alert(
                "traffic_optimization", {"changes": weight_changes}
            )

        # Check for health status changes after optimization
        self.check_health_status_change()

        return weight_changes

    def execute_auto_rollback(self) -> Dict[str, str]:
        """
        Execute automatic rollback for versions failing SLOs.

        Returns a dict mapping version IDs to rollback actions taken.
        """
        if not self.global_slo.auto_rollback_enabled:
            return {}

        violations = self.check_slo_violations()
        rollback_actions = {}

        for version_id, violation_list in violations.items():
            if version_id not in self.versions:
                continue

            config = self.versions[version_id]
            current_weight = config.weight

            # Calculate new weight after reduction
            reduction = self.global_slo.rollback_reduction_percent
            new_weight = current_weight * (1.0 - reduction)

            # Check if version should be disabled
            if new_weight < self.global_slo.min_traffic_percent:
                config.enabled = False
                config.weight = 0.0
                rollback_actions[version_id] = "disabled"
                logger.warning(
                    "Version %s disabled due to repeated " "SLO violations", version_id
                )
            else:
                config.weight = new_weight
                rollback_actions[version_id] = f"traffic_reduced_{new_weight:.2f}"
                logger.warning(
                    "Version %s traffic reduced to %.2f due to " "SLO violations",
                    version_id,
                    new_weight,
                )

            # Redistribute traffic to healthy versions
            self._redistribute_traffic()

        return rollback_actions

    def _redistribute_traffic(self):
        """Redistribute traffic among healthy enabled versions."""
        enabled_versions = [v for v in self.versions.values() if v.enabled]
        if not enabled_versions:
            logger.error("No enabled versions remaining after rollback!")
            return

        total_weight = sum(v.weight for v in enabled_versions)
        if total_weight == 0:
            # Equal distribution if all weights are 0
            equal_weight = 1.0 / len(enabled_versions)
            for version in enabled_versions:
                version.weight = equal_weight
        else:
            # Normalize existing weights
            for version in enabled_versions:
                version.weight = version.weight / total_weight

        logger.info(
            "Traffic redistributed among %d healthy versions", len(enabled_versions)
        )

    def remove_version(self, version_id: str):
        """Remove a version from traffic pool."""
        if version_id in self.versions:
            del self.versions[version_id]
            del self.metrics[version_id]
            logger.info("Removed version %s", version_id)

            # Update default if needed
            if self.default_version == version_id:
                self.default_version = next(iter(self.versions.keys()), None)

    def update_weights(self, version_weights: Dict[str, float]):
        """Update traffic weights for versions."""
        total_weight = sum(version_weights.values())
        if abs(total_weight - 1.0) > 0.01:
            raise ValueError("Version weights must sum to 1.0")

        for version_id, weight in version_weights.items():
            if version_id in self.versions:
                self.versions[version_id].weight = weight

        logger.info("Updated version weights: %s", version_weights)

    def route_request(self, request_id: str) -> str:
        """
        Route a request to a model version based on traffic strategy.

        Args:
            request_id: Unique request identifier
            user_id: Optional user identifier for consistent routing

        Returns:
            Version ID to route to
        """
        if not self.versions:
            raise ValueError("No versions available for routing")

        # Filter enabled versions
        enabled_versions = {vid: v for vid, v in self.versions.items() if v.enabled}

        if not enabled_versions:
            # Fallback to any version if none are enabled
            return self.default_version or next(iter(self.versions.keys()))

        if self.strategy == TrafficStrategy.HASH_BASED:
            return self._hash_based_routing(request_id, enabled_versions)
        elif self.strategy == TrafficStrategy.RANDOM:
            return self._random_routing(enabled_versions)
        elif self.strategy == TrafficStrategy.GRADUAL:
            return self._gradual_routing(enabled_versions)
        else:
            return self.default_version or next(iter(enabled_versions.keys()))

    def _hash_based_routing(
        self, request_id: str, versions: Dict[str, VersionConfig]
    ) -> str:
        """Hash-based routing for consistent user experience."""
        # Create hash from request ID
        hash_value = int(hashlib.md5(request_id.encode()).hexdigest(), 16)
        normalized_hash = hash_value / (2**128 - 1)  # Normalize to [0, 1)

        # Find version based on cumulative weights
        cumulative_weight = 0.0
        for version_id, config in versions.items():
            cumulative_weight += config.weight
            if normalized_hash <= cumulative_weight:
                return version_id

        # Fallback (should not happen with proper weights)
        return next(iter(versions.keys()))

    def _random_routing(self, versions: Dict[str, VersionConfig]) -> str:
        """Random routing based on weights."""
        rand_val = random.random()
        cumulative_weight = 0.0

        for version_id, config in versions.items():
            cumulative_weight += config.weight
            if rand_val <= cumulative_weight:
                return version_id

        return next(iter(versions.keys()))

    def _gradual_routing(self, versions: Dict[str, VersionConfig]) -> str:
        """Gradual rollout - route all traffic to highest weight version."""
        # Find version with highest weight
        best_version = max(versions.items(), key=lambda x: x[1].weight)
        return best_version[0]

    def record_metrics(
        self,
        version_id: str,
        latency: float,
        success: bool,
        accuracy: Optional[float] = None,
    ):
        """Record performance metrics for a version."""
        if version_id not in self.metrics:
            self.metrics[version_id] = TrafficMetrics(version_id=version_id)

        metrics = self.metrics[version_id]
        metrics.requests += 1
        metrics.avg_latency = (
            (metrics.avg_latency * (metrics.requests - 1)) + latency
        ) / metrics.requests

        if not success:
            metrics.errors += 1

        if accuracy is not None:
            # Simple moving average for accuracy
            metrics.accuracy = (
                (metrics.accuracy * (metrics.requests - 1)) + accuracy
            ) / metrics.requests

        metrics.timestamp = time.time()

    def check_health_and_rollback(self) -> List[str]:
        """
        Check version health and trigger rollbacks if needed.

        Returns:
            List of versions that were disabled due to poor performance
        """
        disabled_versions = []

        for version_id, metrics in self.metrics.items():
            if version_id in self.versions:
                config = self.versions[version_id]

                # Check SLO violations
                if not metrics.is_healthy and metrics.requests > 10:
                    logger.warning(
                        ("Version %s failing SLOs: accuracy=%.3f, " "error_rate=%.3f"),
                        version_id,
                        metrics.accuracy,
                        metrics.error_rate,
                    )

                    # Disable version (rollback)
                    config.enabled = False
                    disabled_versions.append(version_id)

                    # Redistribute traffic to remaining versions
                    self._redistribute_traffic()

        # Check for health status changes after rollbacks
        self.check_health_status_change()

        return disabled_versions

    def get_traffic_stats(self) -> Dict[str, Any]:
        """Get current traffic distribution statistics."""
        total_requests = sum(m.requests for m in self.metrics.values())

        stats = {
            "total_requests": total_requests,
            "versions": {},
            "strategy": self.strategy.value,
            "canary_mode": self.canary_mode,
        }

        for version_id, config in self.versions.items():
            metrics = self.metrics.get(version_id, TrafficMetrics(version_id))
            actual_traffic = metrics.requests / max(total_requests, 1)

            stats["versions"][version_id] = {
                "configured_weight": config.weight,
                "actual_traffic": actual_traffic,
                "requests": metrics.requests,
                "errors": metrics.errors,
                "avg_latency": metrics.avg_latency,
                "accuracy": metrics.accuracy,
                "healthy": metrics.is_healthy,
                "enabled": config.enabled,
            }

        return stats

    def enable_canary_mode(self, canary_version: str, traffic_percent: float = 0.1):
        """Enable canary deployment mode."""
        if canary_version not in self.versions:
            raise ValueError(f"Version {canary_version} not found")

        # Set canary version weight
        self.versions[canary_version].weight = traffic_percent

        # Distribute remaining traffic among other versions
        remaining_weight = 1.0 - traffic_percent
        other_versions = [
            [
                v
                for vid, v in self.versions.items()
                if vid != canary_version and v.enabled
            ]
        ]

        if other_versions:
            weight_per_version = remaining_weight / len(other_versions)
            for version in other_versions:
                version.weight = weight_per_version

        self.canary_mode = True
        logger.info(
            ("Enabled canary mode: %.1f%% to %s", traffic_percent * 100, canary_version)
        )

    def promote_canary(self, canary_version: str):
        """Promote canary version to full production."""
        if canary_version not in self.versions:
            raise ValueError(f"Version {canary_version} not found")

        # Set canary as primary version
        self.versions[canary_version].weight = 1.0

        # Disable other versions
        for version_id, config in self.versions.items():
            if version_id != canary_version:
                config.enabled = False

        self.canary_mode = False
        self.default_version = canary_version
        logger.info("Promoted canary version %s to production", canary_version)

    def get_stats(self) -> Dict[str, Any]:
        """Get traffic statistics for all versions."""
        print(f"DEBUG get_stats: versions keys = {list(self.versions.keys())}")
        print(f"DEBUG get_stats: metrics keys = {list(self.metrics.keys())}")

        stats = {
            "total_versions": len(self.versions),
            "active_versions": len([v for v in self.versions.values() if v.enabled]),
            "strategy": self.strategy.value,
            "canary_mode": self.canary_mode,
            "default_version": self.default_version,
            "version_stats": {},
        }

        for version_id, config in self.versions.items():
            metrics = self.metrics.get(version_id)
            print(f"DEBUG: version {version_id}, metrics = {metrics}")
            if metrics:
                print(f"DEBUG: metrics.requests = {metrics.requests}")
                stats["version_stats"][version_id] = {
                    "weight": config.weight,
                    "enabled": config.enabled,
                    "requests": metrics.requests,
                    "errors": metrics.errors,
                    "error_rate": metrics.error_rate,
                    "avg_latency": metrics.avg_latency,
                    "accuracy": metrics.accuracy,
                    "is_healthy": metrics.is_healthy,
                }
            else:
                stats["version_stats"][version_id] = {
                    "weight": config.weight,
                    "enabled": config.enabled,
                    "requests": 0,
                    "errors": 0,
                    "error_rate": 0.0,
                    "avg_latency": 0.0,
                    "accuracy": 0.0,
                    "is_healthy": True,
                }

        return stats

    def check_health_status_change(self) -> None:
        """
        Check for changes in overall system health status and trigger alerts.
        """
        current_stats = self.get_stats()
        active_versions = current_stats["active_versions"]
        total_versions = current_stats["total_versions"]

        # Determine current health status
        if active_versions == 0:
            current_health = "critical"
        elif active_versions < total_versions:
            current_health = "degraded"
        else:
            # Check if all versions are healthy
            all_healthy = all(
                stats.get("is_healthy", True)
                for stats in current_stats["version_stats"].values()
            )
            current_health = "healthy" if all_healthy else "degraded"

        # Check if health status changed
        previous_health = getattr(self, "_previous_health_status", None)
        if previous_health != current_health:
            self._previous_health_status = current_health

            condition = (
                "health_degraded" if current_health != "healthy" else "health_restored"
            )

            # Trigger alert for health status change
            alert_manager.check_and_alert(
                condition,
                {
                    "health_status": current_health,
                    "active_versions": active_versions,
                    "total_versions": total_versions,
                    "previous_status": previous_health,
                },
            )


# Global traffic controller instance
traffic_controller = TrafficController()
