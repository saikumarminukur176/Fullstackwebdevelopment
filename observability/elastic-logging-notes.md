# Operations & Observability Integration Notes

This mock project wires up all four observability tools from the Target Operating Model:

1. **Azure Monitor (Container Insights)**
   - Enabled directly in [aks.bicep](../infra/modules/aks.bicep) via the `omsagent` addon backed by a Log Analytics Workspace ([monitoring.bicep](../infra/modules/monitoring.bicep)).
   - MS Defender for Containers security monitoring is enabled on the same workspace.

2. **Prometheus**
   - The FastAPI service exposes `/metrics` (`http_requests_total`, `http_request_duration_seconds`).
   - Pod annotations (`prometheus.io/scrape`, `prometheus.io/path`, `prometheus.io/port`) are set in [values.yaml](../gitops/charts/incident-api/values.yaml).
   - For Prometheus Operator (`kube-prometheus-stack`), apply [prometheus-servicemonitor.yaml](./prometheus-servicemonitor.yaml).

3. **Elasticsearch + Kibana**
   - The FastAPI app writes structured logs to `stdout`/`stderr` so any DaemonSet collector (Fluent Bit, Filebeat, or Elastic Agent) can ship pod logs to Elasticsearch.
   - Index pattern recommendation: `k8s-pds-incident-api-*`, filtered by `kubernetes.namespace_name` (`incident-dev` / `incident-test`).
   - Suggested Kibana dashboard panels:
     - Request volume by status code (2xx / 4xx / 5xx)
     - P95 latency on `/api/v1/incidents`
     - Pod restarts and readiness probe failures
