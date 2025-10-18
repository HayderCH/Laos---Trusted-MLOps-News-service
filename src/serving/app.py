import logging
import logging.config
import json
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load environment variables from .env file FIRST
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from .version_manager import version_manager
from .traffic_controller import (
    traffic_controller,
    VersionConfig,
    TrafficStrategy,
    GlobalSLO,
)
from .alert_manager import alert_manager
from ..observability.otel_config import (
    setup_opentelemetry,
    instrument_fastapi,
)
from .ab_testing import ab_controller, ExperimentStatus

# Configure logging
# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "json": {
            "format": '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s"}'
        },
        "standard": {"format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "level": "INFO",
        },
        "file": {
            "class": "logging.FileHandler",
            "filename": "logs/fastapi.log",
            "formatter": "json",
            "level": "INFO",
        },
    },
    "root": {"handlers": ["console", "file"], "level": "INFO"},
    "loggers": {
        "uvicorn": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "uvicorn.access": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

logging.config.dictConfig(LOGGING_CONFIG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for FastAPI application.

    Handles startup and shutdown events using the modern FastAPI lifespan approach.
    """
    # Startup logic
    logger.info("Application lifespan started")
    try:
        logger.info("Starting application startup...")
        # Load models synchronously to avoid async issues
        load_models()

        # Initialize OpenTelemetry
        logger.info("Initializing OpenTelemetry...")
        setup_opentelemetry()
        instrument_fastapi(app)
        logger.info("✓ OpenTelemetry initialized successfully")

        logger.info("✓ Application startup completed successfully")
    except Exception as e:
        logger.error(f"✗ Application startup failed: {e}")
        import traceback

        logger.error(f"Traceback: {traceback.format_exc()}")
        # Don't re-raise the exception - allow the app to start anyway

    yield

    # Shutdown logic (if needed)
    logger.info("Application shutting down...")


def startup_handler():
    """
    Startup handler function.
    """
    print("DEBUG: Startup handler called")
    logger.info("Application startup handler started")
    try:
        print("DEBUG: About to call load_models() in startup handler")
        logger.info("Starting application startup...")
        # Load models synchronously
        load_models()
        print("DEBUG: load_models() completed successfully in startup handler")
        logger.info("✓ Application startup completed successfully")
    except Exception as e:
        print(f"DEBUG: Exception in startup handler: {e}")
        logger.error(f"✗ Application startup failed: {e}")
        import traceback

        logger.error(f"Traceback: {traceback.format_exc()}")


def load_models():
    """
    Load model versions from configuration file for state recovery.

    This enables automatic restoration of model versions and traffic weights
    after server restarts or crashes, simulating production recovery.
    """
    try:
        # Load configuration from file
        config = load_model_config()
        logger.info("Starting model recovery from configuration...")
        logger.info(f"Config loaded with {len(config.get('versions', {}))} versions")

        # Register all versions from config
        for version_id, version_config in config["versions"].items():
            logger.info(f"Loading version {version_id}...")
            model_path = version_config["model_path"]
            logger.info(f"  Model path: {model_path}")
            success = version_manager.register_version(version_id, model_path)

            if success:
                logger.info(f"✓ Model version {version_id} loaded")
                desc = version_config.get("description", "No description")
                logger.info(f"  Description: {desc}")

                # Configure traffic controller
                weight_normalized = version_config["weight"] / 100.0
                traffic_controller.add_version(
                    VersionConfig(
                        version_id=version_id,
                        weight=weight_normalized,
                        model_path=model_path,
                        slo_threshold=version_config["slo_threshold"],
                        latency_threshold_ms=version_config.get(
                            "latency_threshold_ms", 100.0
                        ),
                        enabled=version_config["enabled"],
                    )
                )
                logger.info(f"  Traffic weight: {version_config['weight']}%")
            else:
                logger.error(f"✗ Failed to load model version {version_id}")
                # Continue with other versions instead of failing completely

        # Set traffic controller settings
        default_ver = config.get("default_version", "v1.0")
        traffic_controller.default_version = default_ver

        # Set canary mode and strategy from config
        traffic_controller.canary_mode = config.get("canary_mode", False)
        strategy_name = config.get("traffic_strategy", "hash_based")
        if strategy_name == "hash_based":
            traffic_controller.strategy = TrafficStrategy.HASH_BASED
        elif strategy_name == "random":
            traffic_controller.strategy = TrafficStrategy.RANDOM
        elif strategy_name == "gradual":
            traffic_controller.strategy = TrafficStrategy.GRADUAL

        logger.info(f"Default version set to: {default_ver}")
        logger.info(f"Canary mode: {traffic_controller.canary_mode}")
        logger.info(f"Traffic strategy: {strategy_name}")

        # Load global SLO settings
        global_slo_config = config.get("global_slo", {})
        if global_slo_config:
            traffic_controller.global_slo = GlobalSLO(
                max_error_rate=global_slo_config.get("max_error_rate", 0.05),
                latency_p99_threshold_ms=global_slo_config.get(
                    "latency_p99_threshold_ms", 200.0
                ),
                auto_rollback_enabled=global_slo_config.get(
                    "auto_rollback_enabled", True
                ),
                rollback_reduction_percent=global_slo_config.get(
                    "rollback_reduction_percent", 0.5
                ),
                min_traffic_percent=global_slo_config.get("min_traffic_percent", 0.1),
            )
            logger.info("Global SLOs configured successfully")

        logger.info("✓ Model recovery complete - ready for production traffic")

    except Exception as e:
        logger.error(f"✗ Error in model recovery: {e}")
        import traceback

        logger.error(f"Traceback: {traceback.format_exc()}")
        logger.error("Falling back to minimal startup...")
        # Fallback: just load v1.0
        try:
            success = version_manager.register_version(
                "v1.0", "models/baseline_model.pkl"
            )
            if success:
                traffic_controller.add_version(
                    VersionConfig(
                        version_id="v1.0",
                        weight=1.0,
                        model_path="models/baseline_model.pkl",
                        slo_threshold=0.95,
                        enabled=True,
                    )
                )
                logger.info("✓ Fallback: v1.0 loaded successfully")
            else:
                logger.error("✗ Fallback failed - no models available")
                raise RuntimeError("No models could be loaded")
        except Exception as fallback_e:
            logger.error(f"✗ Fallback error: {fallback_e}")
            raise


app = FastAPI(
    title="Trusted News Service",
    description="Multimodal news classifier API with multi-version serving",
    lifespan=lifespan,
)


def load_model_config(config_path: str = "config/model_config.json") -> Dict[str, Any]:
    """
    Load model configuration from JSON file for state recovery.

    This enables automatic restoration of model versions and traffic weights
    after server restarts or crashes.
    """
    if not os.path.exists(config_path):
        logger.warning(f"Config file {config_path} not found, using defaults")
        return {
            "versions": {
                "v1.0": {
                    "model_path": "models/baseline_model.pkl",
                    "weight": 100.0,
                    "enabled": True,
                    "slo_threshold": 0.95,
                    "latency_threshold_ms": 100.0,
                    "description": "Baseline model - auto-loaded default",
                }
            },
            "traffic_strategy": "hash_based",
            "canary_mode": False,
            "default_version": "v1.0",
            "global_slo": {"max_error_rate": 0.05, "latency_p99_threshold_ms": 200.0},
        }

    try:
        with open(config_path, "r") as f:
            config = json.load(f)
        logger.info(f"Loaded model configuration from {config_path}")
        return config
    except Exception as e:
        logger.error(f"Failed to load config {config_path}: {e}")
        # Fallback to defaults
        return {
            "versions": {
                "v1.0": {
                    "model_path": "models/baseline_model.pkl",
                    "weight": 100.0,
                    "enabled": True,
                    "slo_threshold": 0.95,
                    "latency_threshold_ms": 100.0,
                    "description": "Baseline model - config error fallback",
                }
            },
            "traffic_strategy": "hash_based",
            "canary_mode": False,
            "default_version": "v1.0",
            "global_slo": {"max_error_rate": 0.05, "latency_p99_threshold_ms": 200.0},
        }


app = FastAPI(
    title="Trusted News Service",
    description="Multimodal news classifier API with multi-version serving",
)


class NewsInput(BaseModel):
    title: str
    content: str
    image_url: Optional[str] = None  # Optional for future multimodal


class PredictionResponse(BaseModel):
    category: str
    confidence: float
    version: str
    experiment_info: Optional[Dict[str, Any]] = None


class CreateExperimentRequest(BaseModel):
    name: str
    description: str
    control_version: str
    test_versions: List[str]
    traffic_percentage: float = 0.1
    target_sample_size: int = 1000
    primary_metric: str = "accuracy"


class ExperimentResponse(BaseModel):
    id: str
    name: str
    description: str
    control_version: str
    test_versions: List[str]
    status: str
    start_time: Optional[str]
    end_time: Optional[str]
    winner: Optional[str]
    primary_metric: str
    total_participants: int
    is_complete: bool


@app.post("/predict", response_model=PredictionResponse)
async def predict_news(input_data: NewsInput):
    """Predict news category using traffic-controlled model routing."""
    import time

    start_time = time.time()
    version_id = None

    try:
        text = input_data.title + " " + input_data.content

        # Generate request ID for routing (using hash of content
        # for consistency)
        import hashlib

        request_id = hashlib.md5(text.encode()).hexdigest()

        # Check for A/B testing assignment
        experiment_variant = None
        assigned_experiment = None

        # Find active experiments and check assignment
        print(f"DEBUG: Checking A/B assignment for request_id: {request_id}")
        print(f"DEBUG: Active experiments: {list(ab_controller.experiments.keys())}")
        for exp_id, exp in ab_controller.experiments.items():
            print(f"DEBUG: Experiment {exp_id} status: {exp.status}")
            if exp.status == ExperimentStatus.RUNNING:
                print(f"DEBUG: Trying to assign user to experiment {exp_id}")
                variant = ab_controller.assign_user_to_experiment(request_id, exp_id)
                print(f"DEBUG: Assignment result: {variant}")
                if variant:
                    experiment_variant = variant
                    assigned_experiment = exp_id
                    print(
                        f"DEBUG: Assigned to variant {variant} in experiment {exp_id}"
                    )
                    break

        # Route request through traffic controller to get version
        if experiment_variant:
            # Use experiment-assigned version
            for exp in ab_controller.experiments.values():
                if exp.id == assigned_experiment:
                    for variant in exp.variants:
                        if variant.name == experiment_variant:
                            version_id = variant.version_id
                            break
                    break
        else:
            # Normal traffic routing
            version_id = traffic_controller.route_request(request_id)

        # Make prediction using the selected version
        result = version_manager.predict_with_version(version_id, text)

        if result:
            # Record successful prediction metrics
            latency = time.time() - start_time

            # Record A/B testing metrics if this was an experiment request
            if experiment_variant and assigned_experiment:
                ab_controller.record_experiment_metric(
                    assigned_experiment, experiment_variant, "impression", 1.0
                )
                ab_controller.record_experiment_metric(
                    assigned_experiment, experiment_variant, "conversion", 1.0
                )
                ab_controller.record_experiment_metric(
                    assigned_experiment,
                    experiment_variant,
                    "accuracy",
                    result["confidence"],
                )
                ab_controller.record_experiment_metric(
                    assigned_experiment, experiment_variant, "latency", latency
                )

            # Record traffic controller metrics
            if version_id in traffic_controller.metrics:
                metrics = traffic_controller.metrics[version_id]
                metrics.requests += 1
                # Update rolling average latency
                metrics.avg_latency = (
                    (metrics.avg_latency * (metrics.requests - 1)) + latency
                ) / metrics.requests
                # Assume high confidence = good accuracy
                if result["confidence"] > 0.7:
                    metrics.accuracy = (
                        (metrics.accuracy * (metrics.requests - 1)) + 1.0
                    ) / metrics.requests
                else:
                    metrics.accuracy = (
                        (metrics.accuracy * (metrics.requests - 1)) + 0.0
                    ) / metrics.requests

                logger.info(
                    f"Metrics updated for {version_id}: " f"requests={metrics.requests}"
                )

                # Periodically check for SLO violations (every 10 requests)
                if metrics.requests % 10 == 0:
                    logger.info(
                        f"Checking SLO violations after {metrics.requests} requests for {version_id}"
                    )
                    violations = traffic_controller.check_slo_violations()
                    if violations:
                        logger.warning(f"SLO violations detected: {violations}")
            else:
                logger.warning(f"Version {version_id} not found in metrics")

            return PredictionResponse(
                category=result["category"],
                confidence=result["confidence"],
                version=version_id,
                experiment_info=(
                    {
                        "experiment_id": assigned_experiment,
                        "variant": experiment_variant,
                    }
                    if experiment_variant
                    else None
                ),
            )
        else:
            # Record error metrics
            if experiment_variant and assigned_experiment:
                ab_controller.record_experiment_metric(
                    assigned_experiment, experiment_variant, "error", 1.0
                )

            if version_id and version_id in traffic_controller.metrics:
                traffic_controller.metrics[version_id].errors += 1

            raise HTTPException(
                status_code=503, detail="No active model versions available"
            )

    except Exception as e:
        # Record error metrics for the routed version
        latency = time.time() - start_time
        if version_id and version_id in traffic_controller.metrics:
            metrics = traffic_controller.metrics[version_id]
            metrics.requests += 1
            metrics.errors += 1
            metrics.avg_latency = (
                (metrics.avg_latency * (metrics.requests - 1)) + latency
            ) / metrics.requests

        logger.error("Prediction error: %s", e)
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
async def health_check():
    """Health check endpoint with version and traffic information."""
    versions_info = version_manager.list_versions()
    active_versions = version_manager.get_active_versions()
    traffic_stats = traffic_controller.get_stats()

    return {
        "status": "healthy" if active_versions else "unhealthy",
        "active_versions": active_versions,
        "total_versions": len(versions_info),
        "traffic_stats": traffic_stats,
        "versions": versions_info,
    }


@app.get("/versions")
async def get_versions_info():
    """Get information about all registered model versions."""
    return version_manager.list_versions()


@app.post("/versions/{version_id}")
async def register_version(version_id: str, model_path: str):
    """Register a new model version."""
    success = version_manager.register_version(version_id, model_path)
    if success:
        # Add to traffic controller with default config
        traffic_controller.add_version(
            VersionConfig(
                version_id=version_id,
                weight=0.0,  # Start with 0% traffic
                model_path=model_path,
                slo_threshold=0.95,
                enabled=True,
            )
        )
        return {"status": "success", "version": version_id}
    else:
        raise HTTPException(status_code=400, detail="Failed to register version")


@app.put("/traffic/{version_id}/weight")
async def update_traffic_weight(version_id: str, weight: int):
    """Update traffic weight for a version (0-100)."""
    if not 0 <= weight <= 100:
        raise HTTPException(status_code=400, detail="Weight must be 0-100")

    # Convert weight to 0-1 range and update all versions
    weight_dict = {}
    target_weight = weight / 100.0
    remaining_weight = (100 - weight) / 100.0

    for vid in traffic_controller.versions.keys():
        if vid == version_id:
            weight_dict[vid] = target_weight
        else:
            # Split remaining weight equally among other versions
            other_count = len(
                [v for v in traffic_controller.versions.keys() if v != version_id]
            )
            if other_count > 0:
                weight_dict[vid] = remaining_weight / other_count
            else:
                weight_dict[vid] = remaining_weight

    try:
        traffic_controller.update_weights(weight_dict)
        return {"status": "success", "version": version_id, "weight": weight}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/canary/deploy")
async def canary_deploy(weights: Dict[str, float]):
    """
    Perform canary deployment by setting traffic weights for multiple versions.

    Expects weights as percentages that sum to 100
    (e.g., {"v1.0": 70.0, "v2.0": 30.0})
    """
    # Validate input
    if not weights:
        raise HTTPException(
            status_code=400, detail="Weights dictionary cannot be empty"
        )

    # Check if all versions exist
    available_versions = set(traffic_controller.versions.keys())
    requested_versions = set(weights.keys())

    if not requested_versions.issubset(available_versions):
        missing = requested_versions - available_versions
        raise HTTPException(
            status_code=400,
            detail=f"Unknown versions: {list(missing)}. "
            f"Available: {list(available_versions)}",
        )  # Validate weights sum to 100 and are valid percentages
    total_weight = sum(weights.values())
    if abs(total_weight - 100.0) > 0.01:  # Allow small floating point errors
        raise HTTPException(
            status_code=400,
            detail=f"Weights must sum to 100. Current sum: {total_weight}",
        )

    for version, weight in weights.items():
        if not 0 <= weight <= 100:
            raise HTTPException(
                status_code=400,
                detail=f"Weight for {version} must be 0-100. Got: {weight}",
            )

    # Convert to 0-1 range
    normalized_weights = {v: w / 100.0 for v, w in weights.items()}

    # Set weights for specified versions, 0 for others
    weight_dict = {}
    for version in available_versions:
        weight_dict[version] = normalized_weights.get(version, 0.0)

    try:
        traffic_controller.update_weights(weight_dict)
        return {
            "status": "success",
            "deployment": "canary",
            "weights": weights,
            "normalized_weights": normalized_weights,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/traffic-stats")
async def get_traffic_stats():
    """Get traffic routing statistics."""
    return traffic_controller.get_stats()


@app.post("/debug/load-models")
async def debug_load_models():
    """Debug endpoint to manually load models."""
    try:
        load_models()
        return {"status": "success", "message": "Models loaded successfully"}
    except Exception as e:
        import traceback

        return {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc(),
        }


@app.post("/debug/activate-models")
async def debug_activate_models():
    """Debug endpoint to activate all loaded models."""
    try:
        activated_versions = []
        for version_id in version_manager.versions.keys():
            if version_manager.activate_version(version_id):
                activated_versions.append(version_id)

        return {
            "status": "success",
            "message": f"Activated {len(activated_versions)} model versions",
            "activated_versions": activated_versions,
        }
    except Exception as e:
        import traceback

        return {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc(),
        }


@app.post("/debug/generate-metrics")
async def debug_generate_metrics():
    """Debug endpoint to generate sample metrics for dashboard demonstration."""
    try:
        import random

        # Generate sample metrics for each loaded version
        for version_id in traffic_controller.versions.keys():
            # Generate realistic sample data
            num_requests = random.randint(50, 200)
            num_errors = random.randint(0, num_requests // 20)  # 0-5% error rate
            avg_latency = random.uniform(0.05, 0.15)  # 50-150ms
            accuracy = random.uniform(0.85, 0.98)  # 85-98% accuracy

            # Record metrics multiple times to build up realistic data
            for _ in range(num_requests):
                is_error = random.random() < (num_errors / num_requests)
                traffic_controller.record_metrics(
                    version_id=version_id,
                    latency=avg_latency
                    + random.uniform(-0.02, 0.02),  # Add some variance
                    success=not is_error,  # Success is the opposite of error
                    accuracy=accuracy
                    + random.uniform(-0.05, 0.05),  # Add some variance
                )

        return {
            "status": "success",
            "message": "Sample metrics generated successfully",
            "versions_with_metrics": list(traffic_controller.versions.keys()),
        }
    except Exception as e:
        import traceback

        return {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc(),
        }


@app.post("/debug/store-test-results")
async def debug_store_test_results(test_results: Dict[str, Any]):
    """Debug endpoint to store real inference test results."""
    try:
        metrics = test_results.get("metrics", {})
        predictions = test_results.get("predictions", [])

        print(f"DEBUG: Storing {len(predictions)} predictions")
        print(f"DEBUG: Available versions: {list(traffic_controller.versions.keys())}")

        # Record metrics for each prediction
        for prediction in predictions:
            version_id = prediction.get("version", "v1.0")
            latency = prediction.get("latency", 0.1)
            success = prediction.get("predicted") != "Error"
            accuracy = (
                1.0
                if prediction.get("predicted") == prediction.get("ground_truth")
                else 0.0
            )

            print(
                f"DEBUG: Recording metrics for {version_id}: latency={latency}, success={success}, accuracy={accuracy}"
            )
            traffic_controller.record_metrics(
                version_id=version_id,
                latency=latency,
                success=success,
                accuracy=accuracy,
            )

        # Also record aggregate metrics
        total_samples = metrics.get("total_samples", 0)
        avg_accuracy = metrics.get("accuracy", 0.0)
        avg_latency = metrics.get("avg_latency", 0.1)
        error_rate = metrics.get("error_rate", 0.0)

        # Record aggregate metrics across all versions
        for version_id in traffic_controller.versions.keys():
            traffic_controller.record_metrics(
                version_id=version_id,
                latency=avg_latency,
                success=(1 - error_rate),
                accuracy=avg_accuracy,
            )

        return {
            "status": "success",
            "message": f"Stored {len(predictions)} prediction results",
            "aggregate_metrics": {
                "total_samples": total_samples,
                "accuracy": avg_accuracy,
                "avg_latency": avg_latency,
                "error_rate": error_rate,
            },
        }
    except Exception as e:
        import traceback

        return {
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc(),
        }


@app.get("/slo-violations")
async def check_slo_violations():
    """
    Check for Service Level Objective violations across all model versions.

    Returns violations for accuracy, latency, and error rate SLOs.
    """
    violations = traffic_controller.check_slo_violations()
    return {
        "violations_found": len(violations) > 0,
        "violations": violations,
        "total_versions_checked": len(traffic_controller.versions),
        "timestamp": "2025-10-15T00:00:00Z",  # Would use datetime in production
    }


@app.post("/rollback")
async def trigger_rollback():
    """
    Trigger automated rollback for versions failing SLOs.

    This endpoint checks for SLO violations and automatically reduces traffic
    to unhealthy versions, redistributing traffic to healthy versions.
    """
    try:
        rollback_actions = traffic_controller.execute_auto_rollback()

        if rollback_actions:
            return {
                "rollback_triggered": True,
                "actions_taken": rollback_actions,
                "message": "Rollback executed for unhealthy versions",
            }
        else:
            return {
                "rollback_triggered": False,
                "actions_taken": {},
                "message": "No SLO violations found or rollback disabled",
            }
    except Exception as e:
        logger.error(f"Error during rollback: {e}")
        raise HTTPException(status_code=500, detail=f"Rollback failed: {str(e)}")


@app.post("/optimize-traffic")
async def optimize_traffic():
    """
    Optimize traffic distribution based on real-time performance metrics.

    This endpoint analyzes current model performance (accuracy, latency,
    error rate) and automatically adjusts traffic weights to favor
    better-performing versions. Uses composite scoring with weights:
    accuracy (50%), latency (30%), error rate (20%).
    """
    try:
        optimization_result = traffic_controller.optimize_traffic_weights()

        if optimization_result:  # If there are changes, optimization happened
            return {
                "optimization_triggered": True,
                "changes": optimization_result,
                "message": "Traffic weights optimized based on " "performance metrics",
            }
        else:
            return {
                "optimization_triggered": False,
                "changes": {},
                "message": "No optimization needed or insufficient data",
            }
    except Exception as e:
        logger.error(f"Error during traffic optimization: {e}")
        raise HTTPException(
            status_code=500, detail=f"Traffic optimization failed: {str(e)}"
        )


@app.get("/alerts")
async def get_alerts(limit: int = 50):
    """
    Get alert history with optional limit.

    Returns the most recent alerts, useful for monitoring dashboards
    and incident response.
    """
    try:
        alerts = alert_manager.get_alert_history(limit)
        return {
            "alerts": [
                {
                    "id": alert.id,
                    "condition": alert.condition,
                    "severity": alert.severity,
                    "rule_name": alert.rule_name,
                    "message": alert.message,
                    "timestamp": alert.timestamp.isoformat(),
                    "resolved": alert.resolved,
                    "resolved_at": (
                        alert.resolved_at.isoformat() if alert.resolved_at else None
                    ),
                }
                for alert in alerts
            ],
            "total_count": len(alert_manager.alerts),
        }
    except Exception as e:
        logger.error(f"Error retrieving alerts: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve alerts: {str(e)}"
        )


@app.get("/alerts/{alert_id}")
async def get_alert(alert_id: str):
    """
    Get a specific alert by ID.
    """
    try:
        if alert_id not in alert_manager.alerts:
            raise HTTPException(status_code=404, detail="Alert not found")

        alert = alert_manager.alerts[alert_id]
        return {
            "id": alert.id,
            "condition": alert.condition,
            "severity": alert.severity,
            "rule_name": alert.rule_name,
            "message": alert.message,
            "timestamp": alert.timestamp.isoformat(),
            "resolved": alert.resolved,
            "resolved_at": (
                alert.resolved_at.isoformat() if alert.resolved_at else None
            ),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving alert {alert_id}: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve alert: {str(e)}"
        )


@app.post("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    """
    Mark an alert as resolved.
    """
    try:
        if alert_id not in alert_manager.alerts:
            raise HTTPException(status_code=404, detail="Alert not found")

        alert = alert_manager.alerts[alert_id]
        if alert.resolved:
            return {"message": "Alert already resolved"}

        alert_manager.resolve_alert(alert_id)
        return {"message": "Alert resolved successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resolving alert {alert_id}: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to resolve alert: {str(e)}"
        )


@app.get("/alert-rules")
async def get_alert_rules():
    """
    Get all configured alert rules.
    """
    try:
        return {
            "rules": [
                {
                    "name": rule.name,
                    "condition": rule.condition,
                    "severity": rule.severity,
                    "cooldown_minutes": rule.cooldown_minutes,
                    "enabled": rule.enabled,
                    "description": rule.description,
                }
                for rule in alert_manager.rules.values()
            ]
        }
    except Exception as e:
        logger.error(f"Error retrieving alert rules: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve alert rules: {str(e)}"
        )


@app.get("/experiments")
async def get_experiments():
    """
    Get all experiments with their current status and basic metrics.
    """
    try:
        experiments = []
        for exp_id, exp in ab_controller.experiments.items():
            # Calculate total traffic percentage from variants
            total_traffic = sum(variant.traffic_percentage for variant in exp.variants)

            experiments.append(
                {
                    "id": exp.id,
                    "name": exp.name,
                    "description": exp.description,
                    "status": exp.status.value,
                    "control_version": exp.control_version,
                    "test_versions": exp.test_versions,
                    "traffic_percentage": total_traffic,
                    "target_sample_size": exp.target_sample_size,
                    "primary_metric": exp.primary_metric,
                    "participants": len(
                        ab_controller.experiment_metrics.get(exp_id, {})
                    ),
                    "variants": len(exp.variants),
                    "is_complete": exp.status == ExperimentStatus.COMPLETED,
                    "winner": exp.winner,
                }
            )
        return experiments
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get experiments: {str(e)}"
        )


@app.post("/experiments")
async def create_experiment(experiment: CreateExperimentRequest):
    """
    Create a new A/B experiment.
    """
    try:
        experiment_id = ab_controller.create_experiment(
            name=experiment.name,
            description=experiment.description,
            control_version=experiment.control_version,
            test_versions=experiment.test_versions,
            traffic_percentage=experiment.traffic_percentage,
            target_sample_size=experiment.target_sample_size,
            primary_metric=experiment.primary_metric,
        )

        return {"id": experiment_id, "message": "Experiment created successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to create experiment: {str(e)}"
        )


@app.get("/experiments/{experiment_id}")
async def get_experiment(experiment_id: str):
    """
    Get detailed information about a specific experiment.

    Returns experiment configuration, current status, and metrics.
    """
    try:
        experiment = ab_controller.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail="Experiment not found")

        return {
            "id": experiment["id"],
            "name": experiment["name"],
            "description": experiment["description"],
            "status": experiment["status"],
            "control_version": experiment["control_version"],
            "test_versions": experiment["test_versions"],
            "traffic_percentage": experiment["traffic_percentage"],
            "target_sample_size": experiment["target_sample_size"],
            "primary_metric": experiment["primary_metric"],
            "start_time": experiment["start_time"],
            "end_time": experiment["end_time"],
            "winner": experiment["winner"],
            "participants": experiment["participants"],
            "variants": experiment["variants"],
            "is_complete": experiment["is_complete"],
        }
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get experiment: {str(e)}"
        )


@app.post("/experiments/{experiment_id}/start")
async def start_experiment(experiment_id: str):
    """
    Start a draft experiment.
    """
    try:
        success = ab_controller.start_experiment(experiment_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to start experiment")

        return {"message": "Experiment started successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to start experiment: {str(e)}"
        )


@app.post("/experiments/{experiment_id}/stop")
async def stop_experiment(experiment_id: str):
    """
    Stop a running experiment.
    """
    try:
        success = ab_controller.stop_experiment(experiment_id)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to stop experiment")

        return {"message": "Experiment stopped successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to stop experiment: {str(e)}"
        )


if __name__ == "__main__":
    pass
