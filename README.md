# KYC Verification Assistant - Starter Kit

FDE capstone: **Ship and Operate a KYC Verification Service on AWS** (Meridian Bank, synthetic data only).

The data science team built this FastAPI service. It reads a KYC document (OCR text), extracts the
fields, runs four checks plus a watchlist screen, and returns a verification summary with a confidence
score. Low-confidence results go to a human reviewer. Today it only runs on a laptop.

## What is in the kit

| Path | What it is |
|---|---|
| `app/main.py` | FastAPI app: `POST /verify`, `GET /health` |
| `app/screening.py` | Watchlist screening (v1, local list) |
| `tests/test_app.py` | Unit tests (pytest) |
| `requirements.txt`, `requirements-dev.txt` | Runtime and dev dependencies |
| `Dockerfile` | **Deliberately inefficient**: full base image, runs as root, copies everything |
| `samples/*.json` | Synthetic KYC documents for testing |
| `templates/` | Incident runbook and production readiness checklist templates |
| `instructor/` | Pre-provisioning for the instructor: EKS cluster, namespaces, ECR, faulty v2 image |

## Run it on your laptop

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
uvicorn app.main:app --port 8000
curl -s localhost:8000/health
curl -s localhost:8000/verify -H 'content-type: application/json' -d @samples/passport-good.json
```

## Pre-provisioned for you (by the instructor)

| Resource | Name |
|---|---|
| EKS cluster (us-east-1) | `ask-private-eks-kyc` (namespaces `staging`, `production`) |
| ECR repository | `kyc-verification-service` |
| Faulty release | image tag `v2` in the ECR repository (do not deploy until Task 5) |

## Your tasks

1. CI pipeline with secure release controls (`.github/workflows/ci-cd.yml`)
2. Production-grade container (`Dockerfile`, `.dockerignore`)
3. Deploy to Amazon EKS (Deployment, Service, ConfigMap, Secret)
4. Observability (JSON logs with correlation ID, Logs Insights query, SLI/SLO, alarm)
5. Incident: bad release (v2), rollback, postmortem
6. Stakeholder update with BLUF and readiness checklist

Rules from the bank's security team: no secrets or long-lived AWS keys in the repo or in GitHub, no
container runs as root, production needs manual approval, and an on-call engineer who did not build
the service must be able to observe and recover it.
