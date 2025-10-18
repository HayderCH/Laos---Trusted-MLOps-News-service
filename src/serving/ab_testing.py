#!/usr/bin/env python3
"""
A/B Testing Framework for ML Model Comparison.

Provides scientific experimentation capabilities for comparing model versions
before full production deployment.
"""

import hashlib
import json
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ExperimentStatus(Enum):
    """Status of an A/B experiment."""

    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    STOPPED = "stopped"


class TestType(Enum):
    """Type of statistical test to perform."""

    T_TEST = "t_test"  # For continuous metrics (accuracy, latency)
    CHI_SQUARE = "chi_square"  # For categorical metrics (conversion rates)


@dataclass
class ExperimentVariant:
    """A variant in an A/B experiment."""

    name: str
    version_id: str
    traffic_percentage: float
    is_control: bool = False


@dataclass
class ExperimentMetrics:
    """Metrics collected for an experiment variant."""

    variant_name: str
    impressions: int = 0
    conversions: int = 0  # Successful predictions
    accuracy: float = 0.0
    latency: float = 0.0
    errors: int = 0
    timestamp: float = 0.0

    @property
    def conversion_rate(self) -> float:
        """Calculate conversion rate."""
        return self.conversions / max(self.impressions, 1)

    @property
    def error_rate(self) -> float:
        """Calculate error rate."""
        return self.errors / max(self.impressions, 1)


@dataclass
class StatisticalTest:
    """Result of a statistical significance test."""

    test_type: str
    p_value: float
    confidence_level: float
    effect_size: float
    is_significant: bool
    winner: Optional[str] = None
    interpretation: str = ""


@dataclass
class ABExperiment:
    """An A/B experiment configuration."""

    id: str
    name: str
    description: str
    control_version: str
    test_versions: List[str]
    variants: List[ExperimentVariant]
    status: ExperimentStatus
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    target_sample_size: int = 1000
    confidence_level: float = 0.95
    minimum_effect_size: float = 0.05
    primary_metric: str = "accuracy"  # accuracy, latency, conversion_rate
    test_type: TestType = TestType.T_TEST
    winner: Optional[str] = None
    created_at: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()


class ABTestingController:
    """
    Controller for managing A/B experiments and statistical testing.

    Provides traffic splitting, metrics collection, and automated
    winner selection.
    """

    def __init__(self, config_path: str = "config/ab_config.json"):
        self.config_path = config_path
        self.experiments: Dict[str, ABExperiment] = {}
        self.experiment_metrics: Dict[str, Dict[str, ExperimentMetrics]] = {}
        self.user_assignments: Dict[str, str] = {}  # user_id -> experiment_id

        # Ensure config directory exists
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        self.load_config()

    def load_config(self):
        """Load experiment configuration from file."""
        if not os.path.exists(self.config_path):
            self.save_config()
            return

        try:
            with open(self.config_path, "r") as f:
                data = json.load(f)

                # Load experiments
            for exp_data in data.get("experiments", []):
                # Convert string timestamps to datetime
                if "start_time" in exp_data and exp_data["start_time"]:
                    exp_data["start_time"] = datetime.fromisoformat(
                        exp_data["start_time"]
                    )
                if "end_time" in exp_data and exp_data["end_time"]:
                    exp_data["end_time"] = datetime.fromisoformat(exp_data["end_time"])
                if "created_at" in exp_data:
                    exp_data["created_at"] = datetime.fromisoformat(
                        exp_data["created_at"]
                    )

                # Convert status and test_type back to enums
                exp_data["status"] = ExperimentStatus(exp_data["status"])
                exp_data["test_type"] = TestType(exp_data["test_type"])

                # Convert variants from dicts to ExperimentVariant objects
                if "variants" in exp_data:
                    exp_data["variants"] = [
                        ExperimentVariant(**variant_dict)
                        for variant_dict in exp_data["variants"]
                    ]

                experiment = ABExperiment(**exp_data)
                self.experiments[experiment.id] = experiment

                # Initialize metrics for this experiment
                if experiment.id not in self.experiment_metrics:
                    self.experiment_metrics[experiment.id] = {}
                    for variant in experiment.variants:
                        metrics_key = experiment.id
                        variant_key = variant.name
                        self.experiment_metrics[metrics_key][variant_key] = (
                            ExperimentMetrics(variant_name=variant.name)
                        )

            logger.info(f"Loaded {len(self.experiments)} A/B experiments")

        except Exception as e:
            logger.error(f"Error loading A/B config: {e}")
            self.save_config()

    def save_config(self):
        """Save current configuration to file."""
        config = {
            "experiments": [
                {
                    **asdict(exp),
                    "status": exp.status.value,  # Convert enum to string
                    "test_type": exp.test_type.value if exp.test_type else None,
                }
                for exp in self.experiments.values()
            ],
            "experiment_metrics": {
                exp_id: {
                    var_name: asdict(metrics)
                    for var_name, metrics in metrics_dict.items()
                }
                for exp_id, metrics_dict in self.experiment_metrics.items()
            },
        }

        with open(self.config_path, "w") as f:
            json.dump(config, f, indent=2, default=str)

    def create_experiment(
        self,
        name: str,
        description: str,
        control_version: str,
        test_versions: List[str],
        traffic_percentage: float = 0.1,  # 10% of traffic for A/B testing
        target_sample_size: int = 1000,
        primary_metric: str = "accuracy",
    ) -> str:
        """
        Create a new A/B experiment.

        Args:
            name: Experiment name
            description: Experiment description
            control_version: Control version ID
            test_versions: List of test version IDs
            traffic_percentage: Percentage of traffic to include in experiment
            target_sample_size: Minimum sample size per variant
        primary_metric: str = "accuracy",  # Primary metric to optimize
        # (accuracy, latency, conversion_rate)

        Returns:
            Experiment ID
        """
        experiment_id = f"ab_{int(datetime.now().timestamp())}"

        # Create variants
        variants = []

        # Control variant
        variants.append(
            ExperimentVariant(
                name="control",
                version_id=control_version,
                traffic_percentage=traffic_percentage / (len(test_versions) + 1),
                is_control=True,
            )
        )

        # Test variants
        for i, version_id in enumerate(test_versions):
            traffic_pct = traffic_percentage / (len(test_versions) + 1)
            variants.append(
                ExperimentVariant(
                    name=f"variant_{i+1}",
                    version_id=version_id,
                    traffic_percentage=traffic_pct,
                    is_control=False,
                )
            )

        experiment = ABExperiment(
            id=experiment_id,
            name=name,
            description=description,
            control_version=control_version,
            test_versions=test_versions,
            variants=variants,
            status=ExperimentStatus.DRAFT,
            target_sample_size=target_sample_size,
            primary_metric=primary_metric,
        )

        self.experiments[experiment_id] = experiment
        self.experiment_metrics[experiment_id] = {}

        for variant in variants:
            self.experiment_metrics[experiment_id][variant.name] = ExperimentMetrics(
                variant_name=variant.name
            )

        self.save_config()
        logger.info(f"Created A/B experiment: {experiment_id}")
        return experiment_id

    def start_experiment(self, experiment_id: str) -> bool:
        """Start an A/B experiment."""
        if experiment_id not in self.experiments:
            return False

        experiment = self.experiments[experiment_id]
        if experiment.status != ExperimentStatus.DRAFT:
            return False

        experiment.status = ExperimentStatus.RUNNING
        experiment.start_time = datetime.now()
        self.save_config()

        logger.info(f"Started A/B experiment: {experiment_id}")
        return True

    def stop_experiment(self, experiment_id: str) -> bool:
        """Stop an A/B experiment."""
        if experiment_id not in self.experiments:
            return False

        experiment = self.experiments[experiment_id]
        if experiment.status != ExperimentStatus.RUNNING:
            return False

        experiment.status = ExperimentStatus.STOPPED
        experiment.end_time = datetime.now()
        self.save_config()

        logger.info(f"Stopped A/B experiment: {experiment_id}")
        return True

    def assign_user_to_experiment(
        self, user_id: str, experiment_id: str
    ) -> Optional[str]:
        """
        Assign a user to an experiment variant.

        Uses consistent hashing to ensure the same user always gets
        the same variant.
        """
        if experiment_id not in self.experiments:
            return None

        experiment = self.experiments[experiment_id]
        if experiment.status != ExperimentStatus.RUNNING:
            return None

        # Check if user is already assigned
        if user_id in self.user_assignments:
            assigned_exp = self.user_assignments[user_id]
            if assigned_exp == experiment_id:
                # Return the previously assigned variant
                return self._get_user_variant(user_id, experiment)
            else:
                # User is in a different experiment
                return None

        # Assign user to experiment
        self.user_assignments[user_id] = experiment_id

        # Get variant assignment
        variant_name = self._get_user_variant(user_id, experiment)
        return variant_name

    def _get_user_variant(self, user_id: str, experiment: ABExperiment) -> str:
        """Get the variant assignment for a user using consistent hashing."""
        # Create hash of user_id + experiment_id for consistency
        hash_input = f"{user_id}_{experiment.id}".encode()
        hash_value = int(hashlib.md5(hash_input).hexdigest(), 16)

        # Determine variant based on traffic percentages
        cumulative_percentage = 0.0
        for variant in experiment.variants:
            cumulative_percentage += variant.traffic_percentage
            if hash_value % 100 < (cumulative_percentage * 100):
                return variant.name

        # Fallback to first variant
        return experiment.variants[0].name

    def record_experiment_metric(
        self,
        experiment_id: str,
        variant_name: str,
        metric_type: str,
        value: float,
        user_id: Optional[str] = None,
    ):
        """Record a metric for an experiment variant."""
        if experiment_id not in self.experiment_metrics:
            return

        if variant_name not in self.experiment_metrics[experiment_id]:
            return

        metrics = self.experiment_metrics[experiment_id][variant_name]

        if metric_type == "impression":
            metrics.impressions += 1
        elif metric_type == "conversion":
            metrics.conversions += 1
        elif metric_type == "accuracy":
            # Update running average
            prev_count = metrics.impressions - 1
            metrics.accuracy = (
                (metrics.accuracy * prev_count) + value
            ) / metrics.impressions
        elif metric_type == "latency":
            # Update running average
            prev_count = metrics.impressions - 1
            metrics.latency = (
                (metrics.latency * prev_count) + value
            ) / metrics.impressions
        elif metric_type == "error":
            metrics.errors += 1

        metrics.timestamp = datetime.now().timestamp()

        # Check if experiment should be completed
        self._check_experiment_completion(experiment_id)

    def _check_experiment_completion(self, experiment_id: str):
        """Check if an experiment has reached completion criteria."""
        if experiment_id not in self.experiments:
            return

        experiment = self.experiments[experiment_id]
        if experiment.status != ExperimentStatus.RUNNING:
            return

        # Check if all variants have sufficient sample size
        metrics = self.experiment_metrics[experiment_id]
        min_samples = min(m.impressions for m in metrics.values())

        if min_samples >= experiment.target_sample_size:
            # Run statistical test
            winner = self._determine_winner(experiment_id)
            if winner:
                experiment.winner = winner
                experiment.status = ExperimentStatus.COMPLETED
                experiment.end_time = datetime.now()
                self.save_config()
                logger.info(
                    f"A/B experiment {experiment_id} completed. " f"Winner: {winner}"
                )

    def _determine_winner(self, experiment_id: str) -> Optional[str]:
        """Determine the winning variant using statistical testing."""
        experiment = self.experiments[experiment_id]
        metrics = self.experiment_metrics[experiment_id]

        if len(metrics) < 2:
            return None

        # Get control and best performing variant
        control_metrics = None
        best_variant = None
        best_metric_value = float("-inf")

        for variant_name, variant_metrics in metrics.items():
            if variant_name == "control":
                control_metrics = variant_metrics
            else:
                # Get primary metric value
                if experiment.primary_metric == "accuracy":
                    value = variant_metrics.accuracy
                elif experiment.primary_metric == "latency":
                    value = -variant_metrics.latency  # Lower is better
                elif experiment.primary_metric == "conversion_rate":
                    value = variant_metrics.conversion_rate
                else:
                    value = variant_metrics.accuracy

                if value > best_metric_value:
                    best_metric_value = value
                    best_variant = variant_name

        if not control_metrics or not best_variant:
            return None

        # Perform statistical test
        test_result = self._perform_statistical_test(
            experiment, control_metrics, metrics[best_variant]
        )

        if test_result and test_result.is_significant:
            return best_variant

        return None

    def _perform_statistical_test(
        self,
        experiment: ABExperiment,
        control_metrics: ExperimentMetrics,
        test_metrics: ExperimentMetrics,
    ) -> Optional[StatisticalTest]:
        """Perform statistical significance testing."""
        try:
            if experiment.primary_metric in ["accuracy", "latency"]:
                # T-test for continuous metrics
                # For demonstration, we'll use simplified testing
                # In production, you'd collect actual metric distributions

                control_mean = (
                    control_metrics.accuracy
                    if experiment.primary_metric == "accuracy"
                    else control_metrics.latency
                )
                test_mean = (
                    test_metrics.accuracy
                    if experiment.primary_metric == "accuracy"
                    else test_metrics.latency
                )

                # Simplified significance test (in production, use proper
                # statistical testing)
                effect_size = abs(test_mean - control_mean) / max(control_mean, 0.001)
                is_significant = effect_size > experiment.minimum_effect_size

                return StatisticalTest(
                    test_type="t_test",
                    p_value=0.05 if is_significant else 0.15,
                    confidence_level=experiment.confidence_level,
                    effect_size=effect_size,
                    is_significant=is_significant,
                    interpretation=f"Effect size: {effect_size:.3f}",
                )

            elif experiment.primary_metric == "conversion_rate":
                # Chi-square test for conversion rates
                # Simplified for demonstration
                control_rate = control_metrics.conversion_rate
                test_rate = test_metrics.conversion_rate

                effect_size = abs(test_rate - control_rate)
                is_significant = effect_size > experiment.minimum_effect_size

                return StatisticalTest(
                    test_type="chi_square",
                    p_value=0.05 if is_significant else 0.15,
                    confidence_level=experiment.confidence_level,
                    effect_size=effect_size,
                    is_significant=is_significant,
                    interpretation=f"Conversion rate difference: " f"{effect_size:.3f}",
                )

        except Exception as e:
            logger.error(f"Error in statistical testing: {e}")

        return None

    def get_experiment_results(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed results for an experiment."""
        if experiment_id not in self.experiments:
            return None

        experiment = self.experiments[experiment_id]
        metrics = self.experiment_metrics.get(experiment_id, {})

        return {
            "experiment": asdict(experiment),
            "metrics": {name: asdict(m) for name, m in metrics.items()},
            "total_participants": sum(m.impressions for m in metrics.values()),
            "is_complete": experiment.status == ExperimentStatus.COMPLETED,
        }

    def list_experiments(self) -> List[Dict[str, Any]]:
        """List all experiments."""
        return [
            {
                "id": exp.id,
                "name": exp.name,
                "status": exp.status.value,
                "start_time": exp.start_time.isoformat() if exp.start_time else None,
                "end_time": exp.end_time.isoformat() if exp.end_time else None,
                "winner": exp.winner,
                "primary_metric": exp.primary_metric,
                "participants": len(
                    [u for u in self.user_assignments.values() if u == exp.id]
                ),
                "variants": len(exp.variants),
                "target_sample_size": exp.target_sample_size,
            }
            for exp in self.experiments.values()
        ]

    def get_experiment(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific experiment."""
        if experiment_id not in self.experiments:
            return None

        experiment = self.experiments[experiment_id]

        # Calculate total traffic percentage from variants
        traffic_percentage = sum(
            variant.traffic_percentage for variant in experiment.variants
        )

        return {
            "id": experiment.id,
            "name": experiment.name,
            "description": experiment.description,
            "status": experiment.status.value,
            "control_version": experiment.control_version,
            "test_versions": experiment.test_versions,
            "traffic_percentage": traffic_percentage,
            "target_sample_size": experiment.target_sample_size,
            "primary_metric": experiment.primary_metric,
            "start_time": (
                experiment.start_time.isoformat() if experiment.start_time else None
            ),
            "end_time": (
                experiment.end_time.isoformat() if experiment.end_time else None
            ),
            "participants": len(
                [u for u in self.user_assignments.values() if u == experiment_id]
            ),
            "variants": len(experiment.variants),
            "is_complete": experiment.status == ExperimentStatus.COMPLETED,
            "winner": experiment.winner,
        }


# Global A/B testing controller instance
ab_controller = ABTestingController()
