# PDS Mock GitOps — End-to-End Implementation Plan & Step-by-Step Guide

> **Repository:** https://github.com/saikumarminukur176/Fullstackwebdevelopment  
> **Azure DevOps Target:** Organization `BicepTeam` / Project `FullStackWebDevelopment`  
> **Environment Built:** `dev` (`uksouth`, Resource Group `rg-pds-mock-dev`)  
> **Live Dev URL:** http://4.159.161.12/ (AKS LoadBalancer)  
> **Latest `main` Commit:** `db8c8a1` (after PRs #1–#6)

---

## 1. Architecture Overview

```mermaid
flowchart LR
    Dev["Developer (VS Code / Dev Box / WSL2)"] --> GH["GitHub / Azure Repos"]
    GH --> CI["CI Pipeline (GitHub Actions / Azure Pipelines)"]
    CI --> SQ["SonarQube / Ruff + pytest"]
    SQ --> Build["Docker Build (linux/amd64, non-root)"]
    Build --> ACR["ACR Premium (pdsmockacrdev001.azurecr.io)"]
    Build --> PR["GitOps PR with @sha256 Digest"]
    PR --> GitOps["GitOps Manifests (Helm values-dev.yaml)"]
    GitOps --> Argo["ArgoCD (in-cluster: kubernetes.default.svc)"]
    Argo --> AKS["AKS Dev (pds-aks-dev)"]
    ACR --> AKS
    AKS --> Obs["Azure Monitor / Log Analytics / Prometheus / Defender"]
```

### Target Operating Model Mapping

| # | Operating Model Layer | Tooling | Implemented In |
|---|---|---|---|
| 1 | Developer Tooling | VS Code, Git, PowerShell 7, PuTTY | `devbox/imagedefinition.yaml`, `infra/scripts/deploy-infra.ps1` |
| 2 | Dev & Linux Environment | WSL2, Ubuntu, Python 3.12, pip | `devbox/imagedefinition.yaml`, `app/requirements*.txt` |
| 3 | CI/CD | Azure Repos / Pipelines + GitHub Actions | `app/azure-pipelines.yml`, `gitops/azure-pipelines-promote.yml`, `.github/workflows/ci-dev.yml` |
| 4 | Build Execution | Managed DevOps Pool + Docker Engine | `app/Dockerfile`, `docker-compose.yml` |
| 5 | Infrastructure as Code | Bicep, Azure CLI, PowerShell 7 | `infra/main.bicep`, `infra/modules/*.bicep`, `infra/parameters.*.bicepparam` |
| 6 | Security | MS Defender, SonarQube, non-root containers | `app/sonar-project.properties`, `infra/modules/aks.bicep`, `app/Dockerfile` |
| 7 | Deployment | Helm, ArgoCD, AKS, ACR Premium | `gitops/charts/incident-api/`, `gitops/argocd/`, `infra/modules/acr.bicep` |
| 8 | Operations | Azure Monitor, Prometheus, Elasticsearch/Kibana | `infra/modules/monitoring.bicep`, `/metrics`, `observability/` |

---

## 2. Live Azure Dev Resources Created

| Resource | Name | Details |
|---|---|---|
| Subscription | `Azure subscription 1` | `921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98` |
| Resource Group | `rg-pds-mock-dev` | Region: `uksouth` |
| Container Registry | `pdsmockacrdev001` | SKU: `Premium`, Login Server: `pdsmockacrdev001.azurecr.io` |
| AKS Cluster | `pds-aks-dev` | 2 × `Standard_D2ns_v6` (x86_64), RBAC enabled, Azure CNI, `omsagent` + Defender enabled |
| Log Analytics | `pds-law-dev` | SKU: `PerGB2018`, Retention: 30 days |
| RBAC Assignment | `AcrPull` | Assigned to AKS kubelet identity on `pdsmockacrdev001` |
| Container Image | `pds/incident-api:1.0.0` | Digest: `sha256:8cba826776ba499dfd891846a2fdd499e10920be977e6cf5089bbcbefcc1b2bf` |
| Public Endpoint | `pds-dev-incident-api` | `http://4.159.161.12/` (`LoadBalancer`, port `80` → `8000`) |

---

## 3. Repository Structure

```text
Fullstackwebdevelopment/
├── .github/workflows/ci-dev.yml         # GitHub Actions CI (Node 24-compatible actions)
├── devbox/imagedefinition.yaml          # Microsoft Dev Box image definition (schema 1.0)
├── docker-compose.yml                   # Local FastAPI (:8000) + Prometheus (:9090)
├── app/
│   ├── main.py                          # FastAPI app (/, /health, /ready, /metrics, /api/v1/incidents)
│   ├── config.py                        # Env-based settings (APP_*)
│   ├── static/index.html                # Incident Dashboard UI
│   ├── tests/test_main.py               # pytest suite
│   ├── requirements.txt / -dev.txt      # Dependencies
│   ├── Dockerfile                       # Multi-stage hardened non-root image
│   ├── sonar-project.properties         # SonarQube quality gate config
│   └── azure-pipelines.yml              # Azure Pipelines CI -> SonarQube -> ACR -> GitOps PR
├── gitops/
│   ├── azure-pipelines-promote.yml      # Dev -> Test immutable digest promotion pipeline
│   ├── charts/incident-api/             # Helm chart (values.yaml, values-dev.yaml, values-test.yaml)
│   └── argocd/                          # project.yaml, app-dev.yaml, app-test.yaml
├── infra/
│   ├── main.bicep                       # Orchestrates monitoring, acr, and aks modules
│   ├── modules/                         # monitoring.bicep, acr.bicep, aks.bicep
│   ├── parameters.dev.bicepparam        # Dev parameters (Standard_D2ns_v6)
│   ├── parameters.test.bicepparam       # Test parameters
│   └── scripts/deploy-infra.ps1         # PowerShell 7 deployment script with exit-code check
└── observability/
    ├── prometheus.local.yml             # Local Docker Compose Prometheus scrape config
    ├── prometheus-servicemonitor.yaml   # In-cluster Prometheus Operator ServiceMonitor
    └── elastic-logging-notes.md         # Elasticsearch + Kibana integration guide
```

---

## 4. Implementation Plan & Pull Request History

| Phase | PR | Summary | Result |
|---|---|---|---|
| 1. Scaffold & Dev Box | Initial commit (`6a38a97`) | FastAPI microservice, Helm chart, ArgoCD manifests, Bicep IaC, Azure Pipelines, Dev Box `imagedefinition.yaml` (no Claude Code) | Pushed to GitHub |
| 2. GitHub CI Validation | [PR #1](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/1) | Added `.github/workflows/ci-dev.yml` (`ruff`, `pytest`, Docker smoke test, Helm lint, Bicep build, Dev Box YAML check) and upgraded actions to Node 24-compatible versions (`v7` / `v5`) | Merged (`c06fc9d`) |
| 3. Full-Stack UI & Local Stack | [PR #2](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/2) | Added `app/static/index.html` dashboard UI, unit test, `docker-compose.yml`, and `observability/prometheus.local.yml` | Merged (`44b8a28`) |
| 4. ACR Deployment Fix | [PR #3](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/3) | Removed deprecated ACR Notary v1 `trustPolicy` and added `$LASTEXITCODE` check in `deploy-infra.ps1` | Merged (`7cfced1`) |
| 5. AKS VM SKU Fix | [PR #4](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/4) | Changed `aksNodeVmSize` in `parameters.dev.bicepparam` from `Standard_D2s_v3` to available x86_64 SKU `Standard_D2ns_v6` | Merged (`4415edf`) |
| 6. Live Dev Wiring | [PR #5](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/5) | Pinned live ACR digest `sha256:8cba8267...` in `values-dev.yaml` and wired AKS API server URL | Merged (`4ae988b`) |
| 7. ArgoCD GitHub Fix | [PR #6](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/6) | Pointed `project.yaml` and `app-dev.yaml` to live GitHub repo, used in-cluster `https://kubernetes.default.svc`, and kept `service.type: LoadBalancer` | Merged (`db8c8a1`) |

---

## 5. Step-by-Step Deployment Process

### Step 1 — Prerequisites (macOS)
```bash
brew install azure-cli kubernetes-cli helm
az login
```
Clone the repository:
```bash
git clone https://github.com/saikumarminukur176/Fullstackwebdevelopment.git
cd Fullstackwebdevelopment
```

### Step 2 — Run & Verify Locally (Optional)
```bash
docker compose up --build
```
- UI: `http://127.0.0.1:8000/`
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Metrics: `http://127.0.0.1:8000/metrics`
- Prometheus: `http://127.0.0.1:9090/`

### Step 3 — Register Required Azure Provider & Deploy Bicep Infra
```bash
az account show --query "{name:name, id:id}" -o table
az provider register --namespace Microsoft.OperationsManagement --wait

pwsh ./infra/scripts/deploy-infra.ps1 -Environment dev -ResourceGroup rg-pds-mock-dev -WhatIf
pwsh ./infra/scripts/deploy-infra.ps1 -Environment dev -ResourceGroup rg-pds-mock-dev
```
Deployment duration: ~4.5 minutes.

### Step 4 — Build & Push Container Image to ACR Premium
*(Uses local Docker with `--platform linux/amd64` to match `Standard_D2ns_v6` nodes, bypassing `TasksOperationsNotAllowed`.)*
```bash
az acr login --name pdsmockacrdev001
docker build --platform linux/amd64 -t pdsmockacrdev001.azurecr.io/pds/incident-api:1.0.0 app/
docker push pdsmockacrdev001.azurecr.io/pds/incident-api:1.0.0
docker inspect --format='{{index .RepoDigests 0}}' pdsmockacrdev001.azurecr.io/pds/incident-api:1.0.0
```
Record the returned `sha256:...` digest in `gitops/charts/incident-api/values-dev.yaml`.

### Step 5 — Connect to AKS & Install ArgoCD
```bash
az aks get-credentials --resource-group rg-pds-mock-dev --name pds-aks-dev
kubectl create namespace argocd
kubectl apply --server-side --force-conflicts -n argocd \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
```

### Step 6 — Deploy Incident API via Helm (with Public LoadBalancer)
```bash
helm upgrade --install pds-dev ./gitops/charts/incident-api \
  --namespace incident-dev --create-namespace \
  -f ./gitops/charts/incident-api/values.yaml \
  -f ./gitops/charts/incident-api/values-dev.yaml \
  --set service.type=LoadBalancer

kubectl get svc pds-dev-incident-api -n incident-dev -w
```
Access the live app at `http://<EXTERNAL-IP>/` (currently `http://4.159.161.12/`).

### Step 7 — Connect GitHub Repo & Apply ArgoCD App
1. Get the initial ArgoCD `admin` password:
   ```bash
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
   ```
2. Port-forward and open **https://127.0.0.1:8443**:
   ```bash
   kubectl port-forward svc/argocd-server -n argocd 8443:443
   ```
3. In ArgoCD UI → **Settings → Repositories → + Connect Repo**:
   - Via HTTPS
   - URL: `https://github.com/saikumarminukur176/Fullstackwebdevelopment.git`
   - Username: `saikumarminukur176`
   - Password: GitHub Personal Access Token (`repo` scope)
4. Apply the GitOps project and Dev app:
   ```bash
   kubectl apply -f gitops/argocd/project.yaml
   kubectl apply -f gitops/argocd/app-dev.yaml
   kubectl get app incident-api-dev -n argocd
   ```

### Step 8 — Inspect MS Defender & Monitoring
```bash
# Defender status on AKS
az aks show -g rg-pds-mock-dev -n pds-aks-dev --query "securityProfile.defender" -o json
kubectl get pods -n kube-system | grep -i defender
az security pricing show --name Containers
```
Direct Azure Portal links:
- [Resource Group (`rg-pds-mock-dev`)](https://portal.azure.com/#resource/subscriptions/921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98/resourceGroups/rg-pds-mock-dev/overview)
- [AKS Dev (`pds-aks-dev`)](https://portal.azure.com/#resource/subscriptions/921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98/resourceGroups/rg-pds-mock-dev/providers/Microsoft.ContainerService/managedClusters/pds-aks-dev/overview)
- [AKS Dev → Defender](https://portal.azure.com/#resource/subscriptions/921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98/resourceGroups/rg-pds-mock-dev/providers/Microsoft.ContainerService/managedClusters/pds-aks-dev/defender)
- [ACR Premium (`pdsmockacrdev001`)](https://portal.azure.com/#resource/subscriptions/921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98/resourceGroups/rg-pds-mock-dev/providers/Microsoft.ContainerRegistry/registries/pdsmockacrdev001/overview)
- [Bicep Deployment History](https://portal.azure.com/#resource/subscriptions/921c7cb7-6a8a-4d76-aea2-e6a72e5f4f98/resourceGroups/rg-pds-mock-dev/deployments)

*(To enable the subscription-level Defender for Containers `Standard` plan via Bicep, add a `targetScope = 'subscription'` module with `Microsoft.Security/pricings@2024-01-01` named `'Containers'` and `pricingTier: 'Standard'`.)*

---

## 6. Issues Encountered & Resolutions

| Issue | Error | Root Cause | Resolution |
|---|---|---|---|
| Missing CLI locally | `zsh: command not found: az` | Azure CLI not installed on macOS | `brew install azure-cli kubernetes-cli helm` |
| ACR deployment failed | `ContentTrustUnsupported` | Notary v1 Content Trust deprecated on new ACRs | Removed `trustPolicy` block in `infra/modules/acr.bicep` ([PR #3](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/3)) |
| PowerShell masked failure | Printed `Deployment complete` on error | Native command exit code not checked | Added `if ($LASTEXITCODE -ne 0) { throw ... }` in `deploy-infra.ps1` ([PR #3](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/3)) |
| AKS SKU unavailable | `Standard_D2s_v3` restricted in `uksouth` | Subscription quota/SKU restriction | Switched to available x86_64 SKU `Standard_D2ns_v6` ([PR #4](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/4)) |
| Missing provider | `MissingSubscriptionRegistration: Microsoft.OperationsManagement` | Provider not registered on subscription | `az provider register --namespace Microsoft.OperationsManagement --wait` |
| ACR Tasks blocked | `TasksOperationsNotAllowed` | Subscription policy blocks cloud builds | Built locally with `docker build --platform linux/amd64` and `docker push` |
| ArgoCD CRD too large | `applicationsets.argoproj.io` annotations > 262144 bytes | Client-side apply annotation size limit | Re-applied with `kubectl apply --server-side --force-conflicts` |
| ArgoCD cluster not found | `cluster "https://pds-aks-dev-..." not found` | In-cluster ArgoCD uses internal URL | Changed `server` to `https://kubernetes.default.svc` ([PR #6](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/6)) |
| GitHub Actions warnings | Node.js 20 deprecated | Actions pinned to older majors | Upgraded to `actions/checkout@v7`, `setup-python@v7`, `upload-artifact@v7`, `azure/setup-helm@v5` ([PR #1](https://github.com/saikumarminukur176/Fullstackwebdevelopment/pull/1)) |

---

## 7. Next Steps (Test Environment & Azure DevOps)

1. **Test Environment Promotion:** Update `infra/parameters.test.bicepparam` with an available x86_64 SKU (`Standard_D2ns_v6`), deploy `rg-pds-mock-test`, and use `gitops/azure-pipelines-promote.yml` to promote the exact `sha256` digest from `values-dev.yaml` to `values-test.yaml` via an approved PR.
2. **Azure DevOps Integration:** Split `app/` (`app-service`) and `gitops/` (`gitops-manifests`) into separate Azure Repos under `BicepTeam/FullStackWebDevelopment`, create `ManagedDevOpsPool`, `sc-acr-premium`, and `sc-sonarqube`.
3. **Microsoft Dev Box:** Attach `devbox/imagedefinition.yaml` as a Catalog in your Azure Dev Box Dev Center.
4. **Subscription-Level Defender:** Add `infra/modules/defender.bicep` if you want `Standard` Defender for Containers managed in Bicep.

---

## 8. Cleanup (Stop Ongoing Azure Charges)

When you are finished testing or demoing:
```bash
az group delete --name rg-pds-mock-dev --yes --no-wait
```
