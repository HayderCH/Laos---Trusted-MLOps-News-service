# A/B Testing Framework

## Overview

The A/B Testing Framework provides scientific experimentation capabilities for comparing different ML model versions before full production deployment. It enables data-driven decisions about model updates through statistical significance testing and automated winner selection.

## Key Features

- **Traffic Splitting**: Consistent user assignment to experiment variants
- **Statistical Testing**: T-test for continuous metrics, Chi-square for categorical metrics
- **Automated Winner Selection**: Statistical significance-based deployment decisions
- **Real-time Metrics**: Live experiment monitoring and results tracking
- **API Integration**: RESTful endpoints for experiment management
- **Production Ready**: Integrated with existing traffic controller and monitoring

## Architecture

### Core Components

1. **ABTestingController**: Main controller managing experiments and statistical analysis
2. **Experiment Variants**: Control and test groups with configurable traffic percentages
3. **Metrics Collection**: Real-time tracking of impressions, conversions, accuracy, and latency
4. **Statistical Testing**: Automated significance testing with configurable confidence levels

### Data Flow

```
User Request → A/B Assignment → Model Version Selection → Prediction → Metrics Recording → Statistical Analysis
```

## API Endpoints

### Create Experiment

```http
POST /experiments
Content-Type: application/json

{
  "name": "Model Accuracy Test",
  "description": "Testing new model version for improved accuracy",
  "control_version": "v1.0",
  "test_versions": ["v2.0"],
  "traffic_percentage": 0.1,
  "target_sample_size": 1000,
  "primary_metric": "accuracy"
}
```

### List Experiments

```http
GET /experiments
```

### Get Experiment Results

```http
GET /experiments/{experiment_id}
```

### Start Experiment

```http
POST /experiments/{experiment_id}/start
```

### Stop Experiment

```http
POST /experiments/{experiment_id}/stop
```

## Usage Example

### 1. Create an Experiment

```python
import requests

experiment_data = {
    "name": "Accuracy Improvement Test",
    "description": "Testing v2.0 model for better accuracy",
    "control_version": "v1.0",
    "test_versions": ["v2.0"],
    "traffic_percentage": 0.2,  # 20% of traffic
    "target_sample_size": 1000,
    "primary_metric": "accuracy"
}

response = requests.post("http://localhost:8001/experiments", json=experiment_data)
experiment_id = response.json()["experiment_id"]
```

### 2. Start the Experiment

```python
requests.post(f"http://localhost:8001/experiments/{experiment_id}/start")
```

### 3. Monitor Results

```python
response = requests.get(f"http://localhost:8001/experiments/{experiment_id}")
results = response.json()

print(f"Status: {results['experiment']['status']}")
print(f"Participants: {results['total_participants']}")
print(f"Winner: {results['experiment']['winner']}")
```

## Statistical Testing

### Supported Tests

- **T-Test**: For continuous metrics (accuracy, latency)
- **Chi-Square Test**: For categorical metrics (conversion rates)

### Significance Levels

- Default confidence level: 95%
- Minimum effect size: 0.05
- Automated winner selection when statistical significance is achieved

### Metrics Tracked

- **Impressions**: Total requests per variant
- **Conversions**: Successful predictions
- **Accuracy**: Model prediction confidence
- **Latency**: Response time in seconds
- **Errors**: Failed requests

## Configuration

### Experiment Parameters

- `traffic_percentage`: Portion of traffic to include in experiment (0.0-1.0)
- `target_sample_size`: Minimum samples needed per variant for analysis
- `confidence_level`: Statistical confidence level (default: 0.95)
- `minimum_effect_size`: Minimum effect size to consider significant (default: 0.05)
- `primary_metric`: Metric to optimize ("accuracy", "latency", "conversion_rate")

### File Structure

```
config/
├── ab_config.json          # Experiment configurations and metrics
src/serving/
├── ab_testing.py           # Core A/B testing logic
├── app.py                  # FastAPI endpoints
└── traffic_controller.py   # Traffic management integration
```

## Integration with Traffic Controller

The A/B testing framework integrates seamlessly with the existing traffic controller:

1. **User Assignment**: Consistent hashing ensures users stay in the same experiment variant
2. **Version Routing**: Experiment variants override normal traffic routing
3. **Metrics Collection**: Both A/B metrics and traffic metrics are collected
4. **Fallback Logic**: Normal routing applies when no experiments are active

## Best Practices

### Experiment Design

1. **Sample Size**: Ensure adequate sample size for statistical power
2. **Traffic Percentage**: Start with small percentages (10-20%) for safety
3. **Duration**: Run experiments long enough to reach target sample sizes
4. **Metrics**: Choose primary metrics that align with business objectives

### Statistical Considerations

1. **Multiple Testing**: Be aware of multiple comparison problems
2. **Effect Size**: Focus on practical significance, not just statistical significance
3. **Seasonality**: Account for time-based variations in metrics
4. **External Factors**: Monitor for external events that could affect results

### Production Safety

1. **Gradual Rollout**: Start with small traffic percentages
2. **Monitoring**: Closely monitor SLO violations during experiments
3. **Rollback Ready**: Ensure quick rollback capabilities
4. **Stakeholder Communication**: Keep teams informed about active experiments

## Troubleshooting

### Common Issues

1. **Low Traffic**: Experiment may take too long to reach sample size

   - Solution: Increase traffic percentage or reduce target sample size

2. **No Statistical Significance**: Experiment may not detect real differences

   - Solution: Increase sample size or check for actual performance differences

3. **Traffic Imbalance**: Uneven distribution between variants
   - Solution: Check hashing algorithm and traffic percentage calculations

### Monitoring

- Check experiment status via `/experiments/{id}` endpoint
- Monitor SLO violations during experiments
- Review traffic distribution in dashboard
- Validate statistical test results

## Future Enhancements

- **Multi-armed Bandits**: Dynamic traffic allocation based on performance
- **Bayesian Testing**: Alternative statistical approach for smaller samples
- **Segmented Experiments**: Target specific user segments
- **Automated Rollbacks**: Integration with existing rollback system
- **Experiment Templates**: Pre-configured experiment setups
