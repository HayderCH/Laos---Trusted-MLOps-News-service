```notes
This file gives the minimal commands and required files to get the Minimum Viable Deliverable (MVD) running locally.
It assumes you have git, Docker, docker-compose, Python 3.11 and dvc installed.
```

# Quickstart — TrustedNews MLOps ++ (MVD)

Goal: run a reproducible baseline training on a small sample dataset, serve a model with FastAPI via docker‑compose, and view MLflow experiments locally.

Prerequisites
- git
- Docker & docker-compose (or Docker Desktop)
- Python 3.11
- dvc (>=2.x)
- pip (or use poetry/venv)

Local ports used
- MLflow UI : 5000
- FastAPI : 8000
- Streamlit UI : 8501
- Prometheus : 9090 (optional)
- Grafana : 3000 (optional)

Required minimal repository files (create these before first run)
- README.md (short project summary)
- roadmap.md (this file + roadmap.md already provided)
- docker-compose.yml (or infra/docker‑compose.yml)
- src/ (see repo structure in roadmap.md)
- dvc.yaml (DVC pipeline stub)
- params.yaml (hyperparams / thresholds)
- sample_data/ (small reproducible dataset tracked by DVC)
- scripts/quickstart.sh (helper script below)
- infra/mlflow/docker-compose service or a script to start local MLflow server

Minimum example docker-compose (simplified)
- Service: mlflow (local file store), model-server (FastAPI), redis (queue), annotation-ui (Streamlit).
- You can also run mlflow locally via `mlflow ui --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns`

Quickstart commands (copy & run)
1) Clone repo and create branch
```bash
git clone <your-repo-url> trustednews
cd trustednews
git checkout -b feature/mvd-quickstart
```

2) Create & activate venv, install minimal deps (optional if using Docker)
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3) Initialize DVC and fetch sample data
```bash
# in repo root
dvc init --no-scm  # if repo already under git, omit --no-scm
# configure remote (local for MVD)
dvc remote add -d local-storage ./dvc-storage
# add sample data (already placed in sample_data/)
dvc add sample_data/train.jsonl sample_data/val.jsonl sample_data/images/
git add sample_data/*.dvc .gitignore
git commit -m "Add sample dataset pointers (DVC)"
```

4) Start MLflow UI (option A: docker; option B: local)
Option A — Docker:
```bash
docker-compose up -d mlflow
# open http://localhost:5000
```
Option B — Local:
```bash
pip install mlflow
mlflow ui --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns --host 0.0.0.0 --port 5000 &
```

5) Run baseline training (reproducible via dvc pipeline)
- If dvc.yaml is provided with stage `train`, run:
```bash
dvc repro --single-item train
# or
python -m src.models.train --config params.yaml
```
- Check MLflow UI for logged run and metrics.

6) Serve model locally with docker‑compose (FastAPI)
```bash
docker-compose up -d model-server
# model server at http://localhost:8000
curl http://localhost:8000/health
```

7) Start annotation UI (Streamlit) — local example
```bash
docker-compose up -d annotation-ui
# or
streamlit run src/ui/annotation_app.py --server.port 8501
```

8) Trigger a full cycle: annotate → commit DVC new data → retrain
- Annotate 20 low‑confidence items in UI
- The UI writes new labels to `sample_data/annotations/`
- Add & push to DVC:
```bash
dvc add sample_data/annotations/annotated_batch_1.jsonl
git add sample_data/annotations/*.dvc
git commit -m "Add annotated batch 1"
dvc push
```
- Retrain:
```bash
dvc repro train
# or run orchestration script
scripts/retrain_with_new_data.sh
```
- Observe new MLflow run and compare metrics.

9) Run basic CI smoke locally (simulate GitHub Actions)
```bash
# run lint, tests and model smoke checks
ruff src tests
pytest -q
python -m src.tests.model_smoke_test --model-path ./models/latest
```

Essential config files you should create now
- params.yaml — hyperparams and thresholds
```yaml
train:
  lr: 2e-5
  epochs: 3
model_gate:
  min_macro_f1: 0.68
  max_ece: 0.10
```
- dvc.yaml — minimal pipeline
```yaml
stages:
  prepare:
    cmd: python -m src.data.prepare --input sample_data --output data/processed
    deps: ['sample_data/train.jsonl', 'sample_data/val.jsonl']
    outs: ['data/processed']
  train:
    cmd: python -m src.models.train --data data/processed --out models/latest
    deps: ['src/models/train.py', 'data/processed']
    outs: ['models/latest']
```
- docker-compose.yml — services: mlflow, model-server, redis (queue), annotation-ui (Streamlit).
(Provide minimal example in repo; keep services optional for reviewers.)

PR checklist (copy into .github/pull_request_template.md)
- [ ] Code builds and unit tests pass locally.
- [ ] DVC checked: data added/updated via `dvc add` and `.dvc` files committed.
- [ ] MLflow run reproduces locally for the candidate model.
- [ ] Model gates: evaluation metrics meet thresholds in `params.yaml`.
- [ ] Documentation updated (README, DataCard/ModelCard stub).
- [ ] Security scan (bandit/pip-audit) run and no critical issues.

Helpful commands & tips
- Reproducible runs: always run via `dvc repro` so stages execute reproducibly and DVC caches artifacts.
- MLflow: use `mlflow ui` to inspect runs; use MLflow model registry in production to stage/promote models.
- Environment capture: run `pip freeze > requirements.txt` and create SBOM if needed.
- Seeds & determinism: set RANDOM_SEED in params.yaml and log it in MLflow runs.

Where to put results (conventions)
- MLflow experiments: `trustednews/baseline`, `trustednews/privacy`, `trustednews/compression`.
- DVC branches: use `dvc exp` for experiments or `experiment/*` Git branches.
- Model artifacts: `models/{version}/` and register to MLflow registry with signed artifacts.

Next actions (recommended immediate tasks)
1. Create the repo skeleton and commit README.md, roadmap.md and quickstart.md.
2. Add sample dataset and `dvc add` pointers.
3. Implement minimal training script `src/models/train.py` that loads sample data and logs a simple TF/F1 metric to MLflow.
4. Provide docker‑compose with mlflow + model-server minimal services.
5. Run through quickstart steps and record the demo video.

If you want, I can now:
- generate the minimal docker‑compose.yml and dvc.yaml text to paste into your repo, or
- create skeleton code files (`src/models/train.py`, `src/serving/app.py`, `src/ui/annotation_app.py`) and a GitHub Actions workflow for the model gate.

Which of those should I produce next?  