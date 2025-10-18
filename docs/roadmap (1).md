# TrustedNews MLOps ++ — Roadmap

Project goal (single line)

- Build a production‑grade, reproducible multimodal news intelligence platform that demonstrates privacy‑preserving training, model compression for cost‑efficient CPU serving, safe SLO‑driven rollouts, CI model‑quality gates, observability & SRE practices, and a human‑in‑the‑loop active learning loop — with full lineage, governance artifacts and measurable research experiments.

High‑value outcomes (what your jury / employer will care about)

- Reproducible pipelines (DVC + MLflow) and signed model artifacts.
- Privacy experiments (DP / simulated Federated Learning) with ε vs utility curves.
- Compressed ONNX models for CPU fallback with measured cost/latency improvements.
- Safe deployment: canary/blue‑green + automated rollback on SLO breach.
- CI model gates that block bad model PRs (F1 / ECE / fairness thresholds).
- Observable production stack (OpenTelemetry / Prometheus / Grafana) with SLOs and alerting.
- Active learning loop that demonstrably improves low‑confidence slice F1 after N annotations.
- Documentation: DataCard, ModelCard, runbook, SBOM and reproducibility instructions.

Tools and Technologies (specific versions for reproducibility)

- Python: 3.9+ (use pyenv or conda for management)
- PyTorch: 2.0+ with CUDA support for GPU training
- Hugging Face Transformers: 4.30+
- DVC: 3.0+ for data versioning
- MLflow: 2.5+ for experiment tracking
- PostgreSQL: 14+ for metadata storage
- MinIO: latest for object storage
- FastAPI: 0.100+ for serving
- Docker: 24+ for containerization
- Kubernetes: 1.25+ for orchestration
- Prometheus/Grafana: latest for monitoring
- OpenTelemetry: 1.20+ for tracing
- Libraries: scikit-learn, pandas, numpy, matplotlib, seaborn, opencv-python, psycopg2, requests, beautifulsoup4, nlpaug, torchmetrics, fairlearn

Success metrics (examples — pick targets and record in MLflow/notes)

- Macro F1 baseline: >= previous baseline (0.73) or clearly report tradeoffs with privacy/compression.
- Compressed ONNX model: ≥50% model size reduction; CPU p50 <200 ms.
- CI gates: block PRs if Macro‑F1 drop >3% or ECE increases >0.05.
- Canary rollback latency: abort & rollback within ≤10 minutes on SLO breach.
- Active learning: +X% F1 on low‑confidence slice after ≤Y annotations (pick X,Y).
- DP experiments: publish ε for DP runs; target utility drop ≤10% for acceptable ε.

Top‑level architecture (components)

- Data layer: Ingest (news scrapers using Python scripts with requests/beautifulsoup), raw store (MinIO/S3 bucket for images, DVC for versioned text data), Postgres metadata (table: articles with fields id, title, content, image_url, publish_date, source), DVC for versioned datasets (pipelines for data processing).
- Model layer: PyTorch / HF Trainer for multimodal model (text + image classification using CLIP or ViT+BERT); student models for compression (distillation with smaller architectures).
- Retrieval (optional): FAISS/Chroma for vector search in RAG/chatbot (embeddings from model, stored in vector DB).
- Serving: FastAPI (+ gRPC for high-performance inference), Uvicorn ASGI server; versioned endpoints (/v1/predict) and traffic controller service (Python script for A/B testing).
- MLOps: DVC pipelines (dvc.yaml for stages: data_prep, train, eval), MLflow tracking & registry (experiments for runs, models stored as artifacts), signed artifacts (using GPG or similar).
- CI/CD: GitHub Actions for lint/tests + model gates + reproducibility checks (workflows in .github/workflows/, including model_quality_gate.yml).
- Infra: Docker (Dockerfiles for app, db, minio), Docker‑Compose (dev stack with services: app, postgres, minio, mlflow), k8s manifests (deployments, services, HPA with KEDA for autoscaling).
- Observability: OpenTelemetry (instrumentation in FastAPI for traces), Prometheus (metrics scraping), Grafana (dashboards for latency, throughput), Loki for logs (aggregated from containers).
- Annotation UI: Streamlit or React for human review & active learning queue (app in src/ui/, connects to Redis queue for low-confidence samples).
- Governance: DataCard (JSON schema for dataset metadata), ModelCard (model performance, biases), SBOM (generated with syft), dependency scanning (trivy for containers).
- Security: pip-audit / bandit (Python security scans), container image scanning (trivy), signed artifacts (cosign for model signatures).

Data Acquisition Plan

- **Sources**: Use free/public APIs like NewsAPI (newsapi.org) for structured news data, or RSS feeds from reputable sources (BBC, Reuters, AP News) to avoid scraping issues. For images, download from article URLs if available.
- **Legal/Ethical Considerations**: Stick to public data; respect robots.txt and terms of service; avoid copyrighted content; use for research purposes only.
- **Volume**: Start with ~1-5k articles (balanced across categories like politics, sports, tech) to keep dataset manageable.
- **Format**: Store articles as JSON (fields: title, content, url, image_url, date, source); images as files in MinIO.
- **Tools**: Python scripts with requests for API calls, feedparser for RSS, BeautifulSoup for HTML parsing if needed.
- **Steps**:
  1. Sign up for NewsAPI (free tier: 100 requests/day).
  2. Write script to query API with keywords/categories, fetch articles.
  3. Download images and upload to MinIO.
  4. Clean and store metadata in Postgres.
  5. Version with DVC for reproducibility.
- **Fallback**: If APIs limit, use open datasets like AG News or similar news corpora from Hugging Face, supplemented with synthetic images.

Project deliverables

- Codebase with clear layout + README and quickstart.
- DVC pipelines and sample dataset (small reproducible subset).
- MLflow experiments & model artifacts in registry (example entries).
- Dockerfiles + docker‑compose and k8s manifests (or deployment stubs).
- CI workflows (GitHub Actions) : lint, unit tests, data checks, model‑quality gate job.
- Deployed demo (cloud or docker‑compose) or 4‑6 minute demo video.
- Monitoring dashboards and alert rules.
- Documentation: architecture diagram, DataCard, ModelCard, runbook, experiment report with plots.
- Final report with experiments/ablations and quantitative results.

16‑week detailed roadmap (choose 12/16/20 weeks depending on PFE duration)
This plan assumes 16 weeks. Each "week" is one sprint. Mark progress through issues and milestones.

Weeks 0 (prep)

- Deliverables: project charter, success metrics, repo skeleton.
- Tasks:
  - Create repo with branch strategy (main, develop, feature/_, experiment/_).
  - Define coding standards, test policy, PR template, issue templates.
  - Setup project board (GitHub Projects or Jira).
  - Provision minimal infra accounts (GitHub, DockerHub, optional cloud trial).
- Acceptance: repo skeleton, TODO issue list, milestone created.

Weeks 1–2 (data & baseline)

- Goal: baseline multimodal model and reproducible data pipeline.
- Tasks:
  - Collect small sample dataset (~1–5k articles w/ images) and add to DVC (remote=local/minio).
    - Identify reliable data sources (e.g., NewsAPI, RSS feeds from trusted sites like BBC, Reuters, AP News).
    - Implement a Python scraper script using libraries like requests, feedparser, and BeautifulSoup to fetch articles and images.
    - Download and store images in a MinIO bucket; store text data in CSV/JSON format.
    - Initialize DVC in the project, add data files with `dvc add`, and push to a local MinIO remote.
  - Implement ingestion script, basic cleaning, and metadata store into Postgres.
    - Create a Python script (`src/data/ingestion.py`) to parse raw articles, extract key fields (title, content, image URL, date, source).
    - Perform basic text cleaning: remove HTML tags, normalize Unicode, handle missing values using libraries like BeautifulSoup and unicodedata.
    - Set up a PostgreSQL database with a table schema (e.g., articles: id SERIAL PRIMARY KEY, title TEXT, content TEXT, image_url TEXT, publish_date DATE, source VARCHAR(255)).
    - Use psycopg2 or SQLAlchemy to connect and insert cleaned data into Postgres.
  - Implement baseline multimodal training script; log to MLflow.
    - Use PyTorch and Hugging Face Transformers to build a baseline multimodal model (e.g., combine CLIP for image-text or ViT + BERT for classification).
    - Define a training script (`src/models/train_baseline.py`) with data loading (torch.utils.data.DataLoader), model definition, training loop, and evaluation.
    - Integrate MLflow for experiment tracking: log parameters (learning rate, epochs), metrics (loss, accuracy), and model artifacts.
    - Run training on CPU/GPU, save model checkpoints.
  - Notebook: baseline evaluation (class F1, per‑class metrics, calibration).
    - Create a Jupyter notebook (`notebooks/baseline_evaluation.ipynb`) to load the trained model and evaluate on a validation set.
    - Compute macro F1, per-class precision/recall/F1 using sklearn.metrics.classification_report.
    - Calculate Expected Calibration Error (ECE) and plot reliability diagrams using libraries like torchmetrics or custom code.
    - Visualize results with matplotlib/seaborn; log plots to MLflow.
- Acceptance: baseline model run reproducible via DVC + MLflow; baseline metrics logged and exceed thresholds (e.g., Macro F1 >= 0.70).

Weeks 3–4 (robustness & fairness harness + CI smoke)

- Goal: add evaluation harness and CI smoke checks.
- Tasks:
  - Implement adversarial perturbation suite (text perturbations + image noise).
    - Create a Python module (`src/models/robustness.py`) for text perturbations: synonym replacement, character swaps, word deletions using libraries like nlpaug or TextAttack.
    - For images: add noise, blur, rotations using OpenCV or Pillow.
    - Generate perturbed datasets and evaluate model robustness on them.
  - Implement fairness slice metrics and ECE/Brier computations.
    - Define fairness metrics: demographic parity, equal opportunity for slices (e.g., by source, date range) using fairlearn or custom code.
    - Compute Expected Calibration Error (ECE) and Brier score with torchmetrics or sklearn.
    - Create evaluation script (`src/models/eval_fairness.py`) to compute and log these metrics.
  - Add unit tests and smoke tests for training & eval; GitHub Actions basic workflow.
    - Write unit tests for data ingestion, model training functions using pytest (`src/tests/test_data.py`, `src/tests/test_model.py`).
    - Add smoke tests: quick training run on small data, evaluation checks.
    - Set up GitHub Actions workflow (`.github/workflows/ci.yml`) for linting (ruff), running pytest, and basic checks on pull requests.
  - Create baseline robustness/fairness report.
    - Generate a report (notebook or script) summarizing robustness under perturbations and fairness across slices.
    - Include plots and tables; save to `/docs/reports/baseline_robustness_fairness.md`.
- Acceptance: CI runs unit tests and smoke training; robustness harness produces report with metrics (e.g., robustness F1 drop <10%, fairness disparity <0.05).

Weeks 5–6 (active learning & annotation UI)

- Goal: human‑in‑the‑loop annotation + retrain orchestration.
- Tasks:
  - Build annotation UI (Streamlit minimal) that pulls low‑confidence items from queue (Redis).
  - Implement active sampling (uncertainty + diversity heuristics).
  - Hook UI -> writes labels to annotation DB and DVC adds new labeled data.
  - Retrain orchestration: script that versions new data, triggers training pipeline, logs candidate model.
- Acceptance: manual workflow to annotate and trigger retrain end‑to‑end.

Weeks 7–8 (compression & CPU fallback) ✅ COMPLETED

- Goal: produce student/compressed model and CPU ONNX export.
- Tasks:
  - ✅ Implement distillation workflow (teacher -> student) and structured pruning experiment.
  - ✅ Run quantization (post‑training and QAT if needed).
  - ✅ Export compressed model to ONNX; benchmark CPU p50/p95 (Docker container).
  - ✅ Integration: fallback path in serving that loads ONNX when GPU not available.
- Acceptance: compressed ONNX model with documented size/latency tradeoffs.
- Results: 3.8x model compression, 99.12% accuracy retention, 30K FPS ONNX performance, automatic CPU/GPU fallback serving.

Weeks 9–10 (privacy prototypes) ✅

- Goal: DP and/or FL prototypes and privacy vs utility experiments.
- Tasks:
  - ✅ Implement Opacus DP‑SGD training runs; record ε and metrics.
  - ✅ Implement simulated federated learning with FedAvg aggregation.
  - ✅ Produce plots: ε vs Macro‑F1, FL convergence over communication rounds.
- Acceptance: privacy experiment report with reproducible runs.
- Results: Complete privacy suite with DP (ε vs accuracy curves), FL simulation (48% final accuracy), and comprehensive experiment reports.

Weeks 11–12 (deploy + safe rollouts)

- Goal: versioned serving, canary/blue‑green flow and traffic control.
- Tasks:
  - Implement FastAPI server with multi‑version support and a traffic controller (hash‑based splitter).
  - Create Dockerfile(s) and docker‑compose for local demo.
  - Implement canary orchestration script (simulate traffic split; evaluate rollback on metrics).
  - Add policy for automated rollback on SLO metric threshold.
- Acceptance: deployable demo locally with functional canary flow.

Weeks 13–14 (observability, SLOs & chaos) ✅ COMPLETED

- Goal: add full observability and SLOs; validate with chaos tests.
- Tasks:
  - ✅ Integrate OpenTelemetry traces, Prometheus metrics, Grafana dashboard, Loki logs.
  - ✅ Define SLOs and alert rules; implement synthetic traffic generator to stress test.
  - ✅ Run chaos scenarios (node down, CPU spike, slow I/O) to validate alerts & rollback behavior.
- Acceptance: dashboards and alerting trigger in injected failure; documented incident runbook.
- Status: All monitoring components implemented including OpenTelemetry instrumentation, Prometheus metrics collection, Grafana dashboards, Loki logging, Alertmanager alerting, and comprehensive documentation.

Weeks 15–16 (CI model gates, governance & finalization)

- Goal: complete CI gates, governance docs, final report and demo.
- Tasks:
  - Implement model‑quality gate job in GitHub Actions: runs eval, robustness & fairness checks; block PR on failure.
  - Auto‑generate DataCard and ModelCard templates; add SBOM and dependency scan.
  - Polish README, architecture diagrams, reproducible quickstart, demo video, and final report.
- Acceptance: final deliverables ready, CI gates demonstrated, report with experiments.

Experiments & ablation matrix (to document in report)

- DP experiments: baseline vs DP (Opacus) with ε ∈ {0.5,1,2,4} — plot Macro‑F1 vs ε.
- Compression grid: teacher size × student size × quantization type — table for size/latency/accuracy.
- Continual learning: EWC vs replay vs naive fine‑tuning — report catastrophic forgetting percentages.
- Canary policy tests: static vs adaptive bandit rollout — time to detect degradation and false rollback rate.
- Robustness: adversarial training vs detection+abstain — worst‑slice F1 & abstain coverage.

Repo structure (recommended)

- /docs — architecture diagrams, DataCard, ModelCard, runbook
- /data — DVC pointers only (do NOT commit raw large data)
- /src
  - /src/data (ingestion, cleaning)
  - /src/models (training, evaluation)
  - /src/serving (FastAPI)
  - /src/ui (Streamlit/React)
  - /src/mlops (DVC pipelines, MLflow utils)
  - /src/tests
- /infra (docker, docker‑compose, k8s manifests)
- /notebooks (experiments)
- /scripts (quickstart, bench, chaos)
- README.md, quickstart.md, roadmap.md

CI / PR policy (high level)

- Branching: feature/_ for work; experiment/_ for research experiments; main protected.
- PR checks:
  - Lint (ruff), unit tests (pytest), security scan (bandit/pip‑audit).
  - Data smoke check (DVC status + small data sanity tests).
  - Model‑quality gate job (optional on main or as separate workflow) that:
    - Runs evaluation on a held validation set.
    - Runs robustness suite & fairness checks.
    - Compares metrics to baseline thresholds in MODEL_GATES.yaml (F1, ECE, fairness).
    - Fails PR if regressions exceed allowed deltas.
- Manual review required for merging model updates; signed model artifacts and ModelCard must be attached.

Risk management & mitigations

- Risk: infra/costs — Mitigate with small sample datasets and local DVC remotes; benchmark on CPU for cost estimates.
- Risk: privacy experiments complexity — Start with DP (Opacus) before attempting FL/SMPC.
- Risk: time overruns — Prioritize MVP: baseline + DVC + MLflow + serving + CI gates; add advanced features iteratively.
- Risk: reproducibility — pin seeds, record environment (pip freeze/conda-lock), and include SBOM.

Minimum viable deliverable (MVD)

- A repository that reproduces baseline training on sample data via DVC, serves model via FastAPI in docker‑compose, logs experiments to MLflow, and includes a minimal Streamlit UI for annotation + a GitHub Actions workflow that runs unit tests and a model smoke test.

Assumptions and Prerequisites

- Access to news data sources (APIs or scraping permissions); assume free tiers or public data.
- Local development environment with Python 3.9+, Docker, and Git; cloud accounts for optional deployment.
- Basic knowledge of ML (PyTorch), MLOps (DVC/MLflow), and DevOps (Docker/K8s).
- Time allocation: 20-30 hours/week for 16 weeks; adjust weeks if duration changes.
- Hardware: GPU recommended for training; CPU fallback for compression experiments.

How to present this in your PFE deliverables / defense

- Start with user story & pain (news ops need safe, low‑cost ML pipelines).
- Show architecture diagram and demo (live or recorded).
- Present key experiments: DP tradeoffs, compression gains, CI gate demonstration, active learning uplift.
- Live demo or video: annotate a sample, trigger retrain, show MLflow run, deploy canary, trigger rollback.
- Conclude with lessons, tradeoffs, next steps.

If you want, next I will produce:

- quickstart.md that contains the exact commands and minimal files to run the MVD locally (DVC + MLflow + docker‑compose + sample data), or
- a week‑by‑week GitHub Issues list you can paste into your project board.

Which of those two (quickstart.md or GitHub-issues list) do you want now?
