# Trusted News Service - Monitoring & Observability

This document describes the comprehensive monitoring and observability setup for the Trusted News Service, including metrics collection, alerting, logging, and visualization.

## Overview

The monitoring stack consists of:

- **OpenTelemetry**: Distributed tracing and metrics collection
- **Prometheus**: Time-series metrics database and monitoring
- **Grafana**: Visualization and dashboards
- **Alertmanager**: Alert routing and notification
- **Loki**: Log aggregation
- **Promtail**: Log shipping agent

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │───▶│  OpenTelemetry  │───▶│   Prometheus    │
│                 │    │                 │    │                 │
│   Streamlit     │    │  Instrumentation │    │  Metrics DB     │
│   Dashboard     │    └─────────────────┘    └─────────────────┘
└─────────────────┘                              │
                                                 ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│    Promtail     │───▶│      Loki       │    │   Alertmanager  │
│                 │    │                 │    │                 │
│  Log Shipping   │    │  Log Aggregation│───▶│  Notifications  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                 │
                                                 ▼
                                           ┌─────────────────┐
                                           │     Grafana     │
                                           │                 │
                                           │  Dashboards     │
                                           └─────────────────┘
```

## Starting the Monitoring Stack

1. **Start all services**:

   ```bash
   docker-compose up -d
   ```

2. **Access the services**:
   - **Grafana**: http://localhost:3000 (admin/admin)
   - **Prometheus**: http://localhost:9090
   - **Alertmanager**: http://localhost:9093
   - **Loki**: http://localhost:3100

## Metrics Collected

### Application Metrics

- **Request Metrics**: HTTP request count, duration, status codes
- **Experiment Metrics**: A/B testing performance, traffic distribution
- **Traffic Metrics**: Request routing, SLO compliance
- **Error Metrics**: Application errors and exceptions

### System Metrics

- **Resource Usage**: CPU, memory, disk usage
- **Health Checks**: Service availability and responsiveness

## Dashboards

### Overview Dashboard

- Service health status
- Request rate and error rate
- Response time percentiles
- Resource usage

### A/B Testing Dashboard

- Active experiments
- Traffic distribution by variant
- Experiment performance metrics
- Success rates and error rates

## Alerting

### Alert Rules

- **Service Down**: Critical alert when FastAPI is unavailable
- **High Error Rate**: Warning when error rate exceeds 5%
- **High Latency**: Warning when 95th percentile latency > 2s
- **SLO Breach**: Critical alerts for latency and error rate SLO violations
- **Experiment Failures**: Notifications for failed experiments
- **Resource Alerts**: CPU/memory usage warnings

### Alert Channels

- **Email**: Configured for critical alerts
- **Slack**: Configured for critical alerts (requires webhook URL)

## Logging

### Log Collection

- **Application Logs**: Structured JSON logs from FastAPI and Streamlit
- **System Logs**: Container and system-level logs
- **Access Logs**: HTTP request/response logs

### Log Queries

Use Grafana Explore or Loki's query interface:

```
{job="fastapi"} |= "error"
{job="streamlit"} |= "experiment"
```

## Configuration Files

### Prometheus (`infra/monitoring/prometheus.yml`)

- Scrape configurations for all services
- Alert rules file inclusion
- Alertmanager integration

### Alertmanager (`infra/monitoring/alertmanager.yml`)

- Email and Slack notification routing
- Alert grouping and inhibition rules

### Loki (`infra/monitoring/loki-config.yml`)

- Log storage and retention configuration
- Query and indexing settings

### Promtail (`infra/monitoring/promtail-config.yml`)

- Log file discovery patterns
- Log parsing and labeling rules

## SLOs (Service Level Objectives)

### Latency SLO

- **Target**: 95th percentile < 1 second
- **Window**: 10 minutes
- **Alert**: Critical when breached

### Error Rate SLO

- **Target**: < 1% error rate
- **Window**: 10 minutes
- **Alert**: Critical when breached

### Availability SLO

- **Target**: 99.9% uptime
- **Window**: 30 days
- **Alert**: Critical when service down

## Troubleshooting

### Common Issues

1. **Metrics not appearing in Prometheus**

   - Check service health: `curl http://localhost:8000/metrics`
   - Verify Prometheus targets: http://localhost:9090/targets

2. **Logs not appearing in Loki**

   - Check log files exist: `ls -la logs/`
   - Verify Promtail status: `docker logs trusted-news-service-promtail-1`

3. **Alerts not firing**

   - Check alert rules: http://localhost:9090/alerts
   - Verify Alertmanager configuration

4. **Grafana dashboards not loading**
   - Check provisioning: http://localhost:3000/admin/provisioning
   - Verify dashboard JSON syntax

### Debug Commands

```bash
# Check service health
curl http://localhost:8000/health

# View Prometheus metrics
curl http://localhost:9090/api/v1/targets

# Query logs in Loki
curl "http://localhost:3100/loki/api/v1/query_range?query={job=\"fastapi\"}&start=1638360000&end=1638363600"

# Check alert status
curl http://localhost:9093/api/v2/alerts
```

## Security Considerations

- Default Grafana credentials should be changed in production
- Alertmanager email/Slack credentials should be configured
- Network security between services should be implemented
- Log retention policies should be defined
- Access controls for monitoring interfaces

## Scaling Considerations

- **Prometheus**: Consider federation for multi-region deployments
- **Loki**: Implement log retention policies and storage backends
- **Grafana**: Use external database for production
- **Alertmanager**: Configure clustering for high availability

## Next Steps

1. Configure production alert channels (email/Slack)
2. Set up log retention policies
3. Implement metric-based autoscaling
4. Add custom business metrics
5. Set up monitoring for additional services
