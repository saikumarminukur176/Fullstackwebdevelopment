# PDS Mock GitOps Project (Azure DevOps)

A ready-to-use repository template matching the **Target Operating Model** and **Azure DevOps GitOps** architecture:

```text
Developer -> Azure Repos (app) -> Azure Pipelines (Managed DevOps Pool)
          -> SonarQube Quality Gate -> Docker Build & Test -> ACR Premium
          -> Pipeline opens PR with @sha256 digest -> Azure Repos (gitops-manifests)
          -> ArgoCD GitOps Sync -> AKS Dev / Test (promote same digest via approved PR)
```

## Target Operating Model Mapping

| Layer | Slide Tooling | Where It Lives in This Repo |
|---|---|---|
| 1. Developer Tooling | VS Code, Git, PowerShell 7, PuTTY | `devbox/imagedefinition.yaml`, `infra/scripts/deploy-infra.ps1` |
| 2. Dev & Linux Env | WSL2, Ubuntu, Python 3, pip | `devbox/imagedefinition.yaml`, `app/requirements.txt`, `app/requirements-dev.txt` |
| 3. CI/CD | Azure Repos, Azure Pipelines | `app/azure-pipelines.yml` (+ separate `gitops/` folder) |
| 4. Build Execution | Managed DevOps Agent Pools, Docker Engine | `pool.name: ManagedDevOpsPool`, `app/Dockerfile` |
| 5. IaC | Bicep, Azure CLI, PowerShell 7 | `infra/main.bicep`, `infra/modules/*.bicep`, `infra/scripts/deploy-infra.ps1` |
| 6. Security | MS Defender, SonarQube | `app/sonar-project.properties`, non-root `Dockerfile`, AKS Defender profile in `infra/modules/aks.bicep` |
| 7. Deploy | Helm, ArgoCD, AKS, ACR Premium | `gitops/charts/incident-api/`, `gitops/argocd/`, `infra/modules/acr.bicep` |
| 8. Operations | Azure Monitor, Prometheus, Elasticsearch, Kibana | `infra/modules/monitoring.bicep`, `/metrics` endpoint, `observability/` |

## Project Structure

```text
pds-mock-gitops/
├── devbox/
│   └── imagedefinition.yaml         # Microsoft Dev Box image definition (schema 1.0)
├── app/                             # Push to Azure Repo: app-service
│   ├── main.py                      # FastAPI microservice (/health, /ready, /metrics, /api/v1/incidents)
│   ├── config.py                    # Env-based settings
│   ├── tests/test_main.py           # pytest unit tests
│   ├── Dockerfile                   # Hardened multi-stage non-root image
│   ├── sonar-project.properties     # SonarQube scan & coverage config
│   └── azure-pipelines.yml          # CI -> SonarQube -> Docker -> ACR -> GitOps PR
├── gitops/                          # Push to Azure Repo: gitops-manifests
│   ├── azure-pipelines-promote.yml  # Manual pipeline: Dev -> Test digest promotion PR
│   ├── charts/incident-api/         # Helm chart with immutable digest pinning
│   └── argocd/                      # ArgoCD AppProject & Dev/Test Applications
├── infra/                           # Bicep IaC (ACR Premium, AKS, Log Analytics, Defender)
│   ├── main.bicep
│   ├── modules/
│   ├── parameters.dev.bicepparam
│   ├── parameters.test.bicepparam
│   └── scripts/deploy-infra.ps1
└── observability/                   # Prometheus ServiceMonitor & ELK notes
```

## Quick Start (Local)

### Option 1: Docker Compose (Full-Stack App + Prometheus)
```bash
docker compose up --build
```
Then visit:
- `http://127.0.0.1:8000/` — Incident Dashboard UI
- `http://127.0.0.1:8000/docs` — Swagger UI
- `http://127.0.0.1:8000/health` — Liveness probe
- `http://127.0.0.1:8000/metrics` — Prometheus metrics
- `http://127.0.0.1:9090/` — Local Prometheus UI (scraping `api:8000/metrics`)

### Option 2: Python Virtualenv
```bash
cd app
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check .
pytest --cov=. --cov-report=xml:coverage.xml
uvicorn main:app --reload --port 8000
```

## Wiring to Real Azure DevOps, ACR, AKS & ArgoCD

1. **Provision Azure infra** (with PowerShell 7 + Azure CLI):
   ```powershell
   ./infra/scripts/deploy-infra.ps1 -Environment dev -ResourceGroup rg-pds-mock-dev -WhatIf
   ./infra/scripts/deploy-infra.ps1 -Environment dev -ResourceGroup rg-pds-mock-dev
   ./infra/scripts/deploy-infra.ps1 -Environment test -ResourceGroup rg-pds-mock-test
   ```
2. **Create two Azure Repos**:
   - `app-service` (contents of `app/`)
   - `gitops-manifests` (contents of `gitops/`)
3. **Replace placeholders**:
   - `<your-acr-name>.azurecr.io` in `app/azure-pipelines.yml` and `gitops/charts/incident-api/values.yaml`
   - `<org>`, `<project>`, `<aks-dev-api-server>`, `<aks-test-api-server>` in `gitops/argocd/*.yaml`
4. **Create Azure DevOps service connections & pool**:
   - Managed DevOps Pool named `ManagedDevOpsPool`
   - Docker Registry service connection `sc-acr-premium`
   - SonarQube service connection `sc-sonarqube`
   - Grant the project Build Service account `Contribute` & `Create branch` permission on `gitops-manifests` so Stage 3 can open PRs.
5. **Bootstrap ArgoCD on AKS** and apply:
   ```bash
   kubectl apply -f gitops/argocd/project.yaml
   kubectl apply -f gitops/argocd/app-dev.yaml
   kubectl apply -f gitops/argocd/app-test.yaml
   ```
6. **Promote Dev -> Test**:
   - After CI merges a new `sha256` digest into `gitops/charts/incident-api/values-dev.yaml` and ArgoCD syncs AKS Dev, copy the exact same `image.tag` and `image.digest` into `gitops/charts/incident-api/values-test.yaml` on a new branch and open an approved Pull Request in `gitops-manifests`.
