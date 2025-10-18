# Quickstart — Trusted News Service

**Goal**: Set up and run the Trusted News Service with real-time monitoring, A/B testing, and governance compliance.

**Time Estimate**: 5-10 minutes

**Prerequisites**

- Python 3.11+
- Git
- Docker (recommended) or virtual environment
- 4GB RAM minimum

**Local ports used**

- FastAPI Backend: 8000
- Streamlit Dashboard: 8502
- API Documentation: 8000/docs

## Quickstart Commands

### Option A: Docker (Recommended - 2 minutes)

```bash
# 1. Clone repository
git clone <your-repo-url> trusted-news-service
cd trusted-news-service

# 2. Start all services
docker-compose up -d

# 3. Verify services are running
curl http://localhost:8000/health
curl http://localhost:8502/health

# 4. Access applications
# Dashboard: http://localhost:8502
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Option B: Local Development Setup

#### 1. Environment Setup

```bash
# Clone repository
git clone <your-repo-url> trusted-news-service
cd trusted-news-service

# Create virtual environment
python -m venv .venv

# Activate environment
# Windows:
.\.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate
```

#### 2. Install Dependencies

```bash
# Install Python packages
pip install -r requirements.txt

# Optional: Install development tools
pip install ruff black pytest pre-commit
```

#### 3. Start Services

**Automated (Recommended):**

```bash
# Windows
.\run_services.bat

# Linux/Mac
./run_services.sh
```

**Manual:**

```bash
# Terminal 1: FastAPI backend
uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: Streamlit dashboard
streamlit run streamlit_app.py --server.port 8502 --server.address 0.0.0.0
```

## Verification & Testing

### 1. Health Checks

```bash
# API health
curl http://localhost:8000/health

# Dashboard health
curl http://localhost:8502/health

# Expected response: {"status": "healthy"}
```

### 2. Dashboard Testing

1. Open http://localhost:8502
2. Verify **Metrics** tab shows charts
3. Check **A/B Testing** tab loads

### 3. API Testing

```bash
# Get system info
curl http://localhost:8000/info

# List experiments
curl http://localhost:8000/experiments

# Get traffic stats
curl http://localhost:8000/traffic-stats
```

### 4. Create Test Experiment

```bash
# Create A/B test experiment
curl -X POST http://localhost:8000/experiments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Quickstart Test",
    "description": "Testing A/B functionality",
    "traffic_split": {"control": 0.5, "treatment": 0.5},
    "primary_metric": "accuracy",
    "status": "active"
  }'
```

## Governance & Compliance Setup

### Generate Governance Artifacts

```bash
# Generate all governance artifacts
python scripts/generate_governance_artifacts.py

# This creates:
# - docs/datacard.json (dataset documentation)
# - docs/modelcard.json (model documentation)
# - docs/sbom.json (software bill of materials)
# - docs/governance_report.md (compliance summary)
```

### Security Verification

```bash
# Run security scan
pip install pip-audit safety
pip-audit --format json
safety check

# Check for secrets
pip install detect-secrets
detect-secrets scan --all-files
```

## Advanced Configuration

### Environment Variables

Create a `.env` file for custom configuration:

```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
WORKERS=4

# Security
API_KEY=your-secure-api-key-here
SECRET_KEY=your-secret-key-here

# Database (optional)
DATABASE_URL=sqlite:///./trusted_news.db

# Monitoring
PROMETHEUS_ENABLED=true
METRICS_PORT=9090
```

### Docker Customization

Edit `docker-compose.yml` for custom deployment:

```yaml
version: "3.8"
services:
  api:
    build:
      context: .
      dockerfile: Dockerfile.fastapi
    ports:
      - "8000:8000"
    environment:
      - API_PORT=8000
    volumes:
      - ./models:/app/models:ro

  ui:
    build:
      context: .
      dockerfile: Dockerfile.streamlit
    ports:
      - "8502:8502"
    depends_on:
      - api
```

## Troubleshooting

### Common Issues

**Port conflicts:**

```bash
# Find process using port
netstat -ano | findstr :8000  # Windows
lsof -i :8000                # Linux/Mac

# Kill process (replace PID)
taskkill /PID <PID> /F       # Windows
kill -9 <PID>                # Linux/Mac
```

**Memory issues:**

```bash
# Check available memory
docker system df
docker stats

# Increase Docker memory limit in Docker Desktop settings
```

**Import errors:**

```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall

# Check Python version
python --version  # Should be 3.11+
```

**Model loading errors:**

```bash
# Check model files exist
ls -la models/

# Verify model file integrity
python -c "import torch; print('PyTorch working')"
```

### Logs & Debugging

```bash
# Docker logs
docker-compose logs -f api
docker-compose logs -f ui

# Application logs (when running locally)
# FastAPI logs appear in terminal
# Streamlit logs appear in terminal

# Test API endpoints manually
curl -v http://localhost:8000/health
```

## Development Workflow

### Code Quality

```bash
# Lint code
ruff check src/

# Format code
black src/

# Run tests
pytest

# Generate coverage report
pytest --cov=src --cov-report=html
```

### Making Changes

1. **Backend**: Edit `src/serving/` files
2. **Frontend**: Edit `streamlit_app.py`
3. **Models**: Update `models/` directory
4. **Config**: Modify `config/` files

### Testing Changes

```bash
# Run specific tests
pytest tests/test_api.py

# Run with coverage
pytest --cov=src --cov-report=term-missing

# Integration tests
pytest tests/integration/
```

## Production Deployment

### Azure Container Apps

```bash
# Install Azure CLI and AZD
# Follow: https://learn.microsoft.com/en-us/azure/developer/azure-developer-cli/install-azd

# Deploy
azd up

# Monitor
azd monitor
```

### Kubernetes

```bash
# Apply manifests
kubectl apply -f infra/kubernetes/

# Check status
kubectl get pods
kubectl get services
```

## Architecture Overview

```
┌─────────────────┐    HTTP     ┌─────────────────┐
│  Streamlit UI   │◄──────────►│   FastAPI API    │
│  (Port 8502)    │             │   (Port 8000)   │
└─────────────────┘             └─────────────────┘
       │                              │
       │                              ▼
       │                    ┌─────────────────┐
       │                    │ A/B Testing     │
       │                    │ Controller      │
       │                    └─────────────────┘
       │                              │
       │                              ▼
       │                    ┌─────────────────┐
       │                    │ Traffic         │
       │                    │ Controller      │
       │                    └─────────────────┘
       ▼
┌─────────────────┐
│ Monitoring &    │
│ Observability   │
│ (Prometheus/    │
│  Grafana)       │
└─────────────────┘
```

## Next Steps

✅ **Basic setup complete!** Now explore:

1. **Dashboard Features**

   - Real-time metrics visualization
   - A/B experiment management
   - Alert monitoring

2. **API Capabilities**

   - Model prediction endpoints
   - Experiment lifecycle management
   - Traffic control APIs

3. **Governance**

   - Review generated artifacts in `docs/`
   - Understand compliance requirements
   - Set up monitoring alerts

4. **Advanced Features**
   - Custom model deployment
   - Experiment statistical analysis
   - Production scaling

## Support

- 📖 **Documentation**: Check `docs/` directory
- 🐛 **Issues**: Create GitHub issues
- 💬 **Discussions**: Use GitHub discussions
- 📧 **Security**: Report via security advisories

**Happy deploying! 🚀**
