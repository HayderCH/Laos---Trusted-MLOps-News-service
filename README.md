# Trusted News Service

A production-grade news intelligence platform with modern MLOps practices, featuring real-time monitoring, A/B testing, and automated model deployment.

## Features

- **Real-time Monitoring**: Live system metrics, SLO tracking, and performance visualization
- **A/B Testing Framework**: Complete experiment management with traffic allocation and statistical analysis
- **Modern Dashboard**: Streamlit-based UI for monitoring and experiment management
- **FastAPI Backend**: RESTful API for model serving and experiment control
- **Automated Deployments**: Safe rollouts with rollback capabilities
- **Observability**: Comprehensive logging and alerting system

## Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd trusted-news-service

# Start all services
docker-compose up -d

# Access the applications
# Streamlit Dashboard: http://localhost:8502
# FastAPI API: http://localhost:8000
# API Documentation: http://localhost:8000/docs
```

### Option 2: Local Development

#### Prerequisites

- Python 3.11+
- Git
- Virtual environment (recommended)

#### Installation & Setup

1. **Clone the repository**:

   ```bash
   git clone <repository-url>
   cd trusted-news-service
   ```

2. **Create and activate virtual environment**:

   ```bash
   python -m venv .venv
   # Windows
   .\.venv\Scripts\activate
   # Linux/Mac
   source .venv/bin/activate
   ```

3. **Install dependencies**:

   ```bash
   pip install -r requirements.txt
   ```

4. **Start the services**:

   ```bash
   # Terminal 1: Start FastAPI backend
   uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload

   # Terminal 2: Start Streamlit dashboard
   streamlit run streamlit_app.py
   ```

5. **Access the applications**:
   - **Streamlit Dashboard**: http://localhost:8502
   - **FastAPI API**: http://localhost:8000
   - **API Documentation**: http://localhost:8000/docs

## Architecture

### Backend (FastAPI)

- **Model Serving**: RESTful endpoints for prediction and model management
- **Experiment Management**: Create, start, stop, and monitor A/B tests
- **Traffic Control**: Route requests between model versions
- **Metrics Collection**: Real-time performance and SLO monitoring
- **Alert System**: Automated alerts for system issues

### Frontend (Streamlit)

- **Metrics Dashboard**: Real-time charts for traffic, performance, and SLOs
- **A/B Testing Interface**: Complete experiment lifecycle management
- **Alert Monitoring**: Live alert display and management
- **Version Control**: Model version tracking and comparison

## API Endpoints

### Core Endpoints

- `GET /health` - Service health check
- `POST /predict` - Model prediction
- `GET /traffic-stats` - Traffic statistics
- `GET /alerts` - System alerts

### A/B Testing Endpoints

- `GET /experiments` - List all experiments
- `POST /experiments` - Create new experiment
- `GET /experiments/{id}` - Get experiment details
- `PUT /experiments/{id}` - Update experiment
- `DELETE /experiments/{id}` - Delete experiment

## Dashboard Features

### Metrics Tab

- **Traffic Overview**: Request volume and distribution charts
- **Performance Metrics**: Latency, accuracy, and throughput graphs
- **SLO Monitoring**: Service level objective tracking
- **System Health**: Real-time health indicators

### A/B Testing Tab

- **Experiment Overview**: Active experiments with key metrics
- **Experiment Creation**: Guided workflow for new A/B tests
- **Traffic Allocation**: Real-time traffic distribution monitoring
- **Results Analysis**: Statistical analysis and performance comparison
- **Experiment Management**: Start, stop, and modify experiments

## Governance & Compliance

The Trusted News Service implements comprehensive governance practices for responsible AI deployment:

### Generated Artifacts

- **DataCard** (`docs/datacard.json`): Dataset documentation following DataCards standard
- **ModelCard** (`docs/modelcard.json`): Model documentation following Google's Model Card standard
- **SBOM** (`docs/sbom.json`): Software Bill of Materials in CycloneDX format
- **Governance Report** (`docs/governance_report.md`): Comprehensive compliance assessment

### Generating Governance Artifacts

```bash
# Generate all governance artifacts
python scripts/generate_governance_artifacts.py

# Or generate individually
python scripts/generate_datacard.py
python scripts/generate_modelcard.py
python scripts/generate_sbom.py
```

### Compliance Features

- **Automated Quality Gates**: CI/CD pipeline with model performance validation
- **Security Scanning**: Dependency vulnerability scanning and secret detection
- **Bias Monitoring**: Automated fairness and bias detection in model predictions
- **Audit Logging**: Comprehensive logging for compliance and debugging
- **Access Control**: Role-based access control for system administration

## Security

### Authentication & Authorization

- API key authentication for external access
- Role-based access control (RBAC) for administrative functions
- Secure credential management with Azure Key Vault integration

### Data Protection

- End-to-end encryption for sensitive data
- GDPR compliance with data minimization principles
- Privacy-preserving techniques for model training

### Security Monitoring

- Real-time security event monitoring
- Automated vulnerability scanning
- Incident response procedures

## Deployment

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum, 16GB recommended
- Azure subscription (for cloud deployment)

### Local Development Deployment

```bash
# 1. Clone and setup
git clone <repository-url>
cd trusted-news-service

# 2. Start services with Docker
docker-compose up -d

# 3. Verify deployment
curl http://localhost:8000/health
curl http://localhost:8502/health
```

### Production Deployment

#### Option 1: Azure Container Apps

```bash
# Deploy to Azure Container Apps
azd up

# This will:
# - Build and push container images
# - Create Azure Container Apps environment
# - Configure networking and scaling
# - Set up monitoring and logging
```

#### Option 2: Kubernetes

```bash
# Deploy to Kubernetes cluster
kubectl apply -f infra/kubernetes/

# Verify deployment
kubectl get pods
kubectl get services
```

#### Option 3: Manual Docker Deployment

```bash
# Build images
docker build -f Dockerfile.fastapi -t trusted-news-api:latest .
docker build -f Dockerfile.streamlit -t trusted-news-ui:latest .

# Run services
docker run -d -p 8000:8000 --name api trusted-news-api:latest
docker run -d -p 8502:8502 --name ui trusted-news-ui:latest
```

### Environment Configuration

Create a `.env` file with the following variables:

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# Database
DATABASE_URL=postgresql://user:password@localhost/trusted_news

# Azure Configuration (for cloud deployment)
AZURE_SUBSCRIPTION_ID=your-subscription-id
AZURE_RESOURCE_GROUP=trusted-news-rg
AZURE_LOCATION=eastus

# Security
API_KEY=your-secure-api-key
SECRET_KEY=your-secret-key

# Monitoring
PROMETHEUS_URL=http://localhost:9090
GRAFANA_URL=http://localhost:3000
```

## Runbooks

### Daily Operations

#### Health Checks

```bash
# API health check
curl http://localhost:8000/health

# UI health check
curl http://localhost:8502/health

# Database connectivity
python -c "import psycopg2; psycopg2.connect(os.environ['DATABASE_URL'])"
```

#### Monitoring Dashboards

- **Grafana**: http://localhost:3000 (metrics and visualization)
- **Prometheus**: http://localhost:9090 (metrics collection)
- **Streamlit Dashboard**: http://localhost:8502 (application monitoring)

### Incident Response

#### High Latency Issues

1. Check system metrics in Grafana
2. Review application logs
3. Scale up container resources if needed
4. Restart services if necessary

#### Model Performance Degradation

1. Check model quality metrics in monitoring dashboard
2. Review recent model predictions
3. Trigger model retraining if performance below threshold
4. Rollback to previous model version if needed

#### Security Incidents

1. Isolate affected systems
2. Review security logs and alerts
3. Update security policies
4. Notify stakeholders and regulatory bodies if required

### Backup and Recovery

#### Data Backup

```bash
# Database backup
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql

# Model artifacts backup
az storage blob upload-batch --source models/ --destination models-backup
```

#### Recovery Procedures

```bash
# Database recovery
psql $DATABASE_URL < backup_file.sql

# Model recovery
az storage blob download-batch --source models-backup --destination models/
```

## Troubleshooting

### Common Issues

#### Container Won't Start

```bash
# Check container logs
docker logs <container-name>

# Check system resources
docker system df
docker stats
```

#### Model Loading Errors

```bash
# Check model file permissions
ls -la models/

# Verify model file integrity
python -c "import torch; torch.load('models/model.pt')"
```

#### Database Connection Issues

```bash
# Test database connectivity
python -c "
import psycopg2
try:
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    print('Database connection successful')
except Exception as e:
    print(f'Database connection failed: {e}')
"
```

### Performance Optimization

#### Memory Issues

- Increase container memory limits in docker-compose.yml
- Use model quantization for reduced memory footprint
- Implement model caching for frequently used models

#### Latency Issues

- Enable response caching
- Use async processing for heavy computations
- Optimize database queries and indexes

## Contributing

### Development Workflow

1. **Setup Development Environment**:

   ```bash
   git clone <repository-url>
   cd trusted-news-service
   python -m venv .venv
   source .venv/bin/activate  # Linux/Mac
   # or .\.venv\Scripts\activate  # Windows
   pip install -r requirements.txt
   ```

2. **Run Quality Checks**:

   ```bash
   # Lint code
   ruff check src/

   # Run tests
   pytest

   # Generate governance artifacts
   python scripts/generate_governance_artifacts.py
   ```

3. **Submit Changes**:
   - Create feature branch from `develop`
   - Implement changes with tests
   - Update documentation as needed
   - Submit pull request with quality gate checks

### Code Quality Standards

- **Linting**: Ruff for Python code quality
- **Testing**: pytest with minimum 80% coverage
- **Documentation**: Update README and docstrings for new features
- **Security**: Run security scans before committing
- **Governance**: Update DataCard/ModelCard for data/model changes

## License

MIT License - see LICENSE file for details.
