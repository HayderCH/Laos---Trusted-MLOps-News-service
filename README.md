# Trusted News Service

A production-grade, reproducible multimodal news intelligence platform demonstrating MLOps best practices, including privacy-preserving training, model compression, safe deployments, CI model-quality gates, observability, and active learning.

## Features

- Multimodal news classification (text + images)
- Reproducible pipelines with DVC and MLflow
- Privacy experiments (Differential Privacy)
- Model compression for CPU serving
- Safe canary/blue-green rollouts
- CI/CD with model quality gates
- Observability stack (Prometheus, Grafana)
- Active learning loop
- Full governance (DataCard, ModelCard, SBOM)

## Quick Start

See [quickstart.md](docs/quickstart.md) for detailed setup instructions.

## Project Structure

- `src/`: Source code
  - `data/`: Data ingestion and cleaning
  - `models/`: Training and evaluation
  - `serving/`: FastAPI server
  - `ui/`: Annotation UI
  - `mlops/`: DVC pipelines, MLflow utils
  - `tests/`: Unit and integration tests
- `infra/`: Docker, docker-compose, k8s manifests
- `notebooks/`: Experiment notebooks
- `scripts/`: Utility scripts
- `data/`: DVC pointers (no raw data)
- `docs/`: Documentation, roadmap, reports

## Roadmap

See [roadmap.md](docs/roadmap.md) for the 16-week development plan.

## Contributing

- Follow coding standards (Black, Ruff)
- Use feature branches
- PRs require reviews and CI passes

## License

[MIT License](LICENSE)
