"""
OpenTelemetry configuration for observability.
Configures tracing, metrics, and logging for the Trusted News Service.
"""

import os
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

# Optional instrumentation imports
try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor

    FASTAPI_INSTRUMENTATION_AVAILABLE = True
except ImportError:
    FastAPIInstrumentor = None
    RequestsInstrumentor = None
    FASTAPI_INSTRUMENTATION_AVAILABLE = False

# Optional prometheus imports
try:
    from opentelemetry.sdk.metrics import MeterProvider
    from opentelemetry.exporter.prometheus import PrometheusMetricReader
    from opentelemetry.metrics import set_meter_provider
    from prometheus_client import start_http_server, Counter, Histogram, Gauge

    PROMETHEUS_AVAILABLE = True
except ImportError:
    MeterProvider = None
    PrometheusMetricReader = None
    set_meter_provider = None
    start_http_server = None
    Counter = None
    Histogram = None
    Gauge = None
    PROMETHEUS_AVAILABLE = False


# Prometheus metrics (only if available)
if PROMETHEUS_AVAILABLE:
    REQUEST_COUNT = Counter(
        "http_requests_total",
        "Total number of HTTP requests",
        ["method", "endpoint", "status_code"],
    )

    REQUEST_LATENCY = Histogram(
        "http_request_duration_seconds",
        "HTTP request latency in seconds",
        ["method", "endpoint"],
        buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
    )

    ACTIVE_CONNECTIONS = Gauge("active_connections", "Number of active connections")
else:
    REQUEST_COUNT = None
    REQUEST_LATENCY = None
    ACTIVE_CONNECTIONS = None

if PROMETHEUS_AVAILABLE:
    EXPERIMENT_COUNT = Counter(
        "experiments_total", "Total number of experiments created", ["status"]
    )

    TRAFFIC_VIOLATIONS = Counter(
        "traffic_violations_total",
        "Total number of traffic violations",
        ["violation_type"],
    )
else:
    EXPERIMENT_COUNT = None
    TRAFFIC_VIOLATIONS = None


def setup_opentelemetry(
    app_name: str = "trusted-news-service", service_version: str = "1.0.0"
):
    """
    Initialize OpenTelemetry tracing and metrics.
    """

    # Set up tracing
    trace.set_tracer_provider(TracerProvider())
    tracer_provider = trace.get_tracer_provider()

    otlp_exporter = OTLPSpanExporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"),
        insecure=True,
    )

    span_processor = BatchSpanProcessor(otlp_exporter)
    tracer_provider.add_span_processor(span_processor)

    # Set service name and version
    resource = trace.get_tracer_provider().resource
    trace.get_tracer_provider()._resource = resource.create(
        {
            "service.name": app_name,
            "service.version": service_version,
        }
    )

    # Set up metrics with Prometheus (if available)
    if PROMETHEUS_AVAILABLE:
        prometheus_reader = PrometheusMetricReader()
        meter_provider = MeterProvider(metric_readers=[prometheus_reader])
        set_meter_provider(meter_provider)

        start_http_server(
            port=int(os.getenv("PROMETHEUS_METRICS_PORT", "8001")), addr="0.0.0.0"
        )

    return trace.get_tracer(__name__)


def instrument_fastapi(app):
    """
    Instrument FastAPI application with OpenTelemetry.
    """
    if FASTAPI_INSTRUMENTATION_AVAILABLE:
        # Instrument FastAPI
        FastAPIInstrumentor.instrument_app(app)

        # Instrument outgoing HTTP requests
        RequestsInstrumentor().instrument()


def get_tracer(name: str):
    """
    Get a tracer instance for custom instrumentation.
    """
    return trace.get_tracer(name)


def record_request_metrics(
    method: str, endpoint: str, status_code: int, duration: float
):
    """
    Record custom metrics for requests.
    """
    if PROMETHEUS_AVAILABLE and REQUEST_COUNT and REQUEST_LATENCY:
        REQUEST_COUNT.labels(
            method=method, endpoint=endpoint, status_code=status_code
        ).inc()
        REQUEST_LATENCY.labels(method=method, endpoint=endpoint).observe(duration)


def record_experiment_metrics(status: str):
    """
    Record experiment creation metrics.
    """
    if PROMETHEUS_AVAILABLE and EXPERIMENT_COUNT:
        EXPERIMENT_COUNT.labels(status=status).inc()


def record_traffic_violation(violation_type: str):
    """
    Record traffic violation metrics.
    """
    if PROMETHEUS_AVAILABLE and TRAFFIC_VIOLATIONS:
        TRAFFIC_VIOLATIONS.labels(violation_type=violation_type).inc()
