# Local Kubernetes (`kind`) & Observability Guide

## Observability Endpoints

- **Structured JSON logs**: every request emits JSON containing `timestamp`, `level`, `logger`, `request_id`, and `message`, and echoes `X-Request-ID` in the response header.
- **Prometheus metrics**: `GET /metrics` exposes:
  - `deskmind_http_requests_total` (labels: `method`, `path`, `status`)
  - `deskmind_http_request_duration_seconds` (labels: `method`, `path`)
  - `deskmind_llm_errors_total` (label: `task`)
  - `deskmind_cache_hits_total`

## Run Locally on `kind`

1. Create cluster, build/load image, and deploy manifests:
   ```bash
   make kind-up
   ```
2. Forward the service port and check health + metrics:
   ```bash
   kubectl port-forward svc/deskmind-api 8000:8000
   curl http://localhost:8000/health
   curl http://localhost:8000/metrics
   ```
3. Replace `k8s/secret.example.yaml` with a real secret created out-of-band before running live LLM requests:
   ```bash
   kubectl create secret generic deskmind-secrets --from-literal=LLM_API_KEY="YOUR_KEY" --dry-run=client -o yaml | kubectl apply -f -
   ```
4. Tear down the local cluster:
   ```bash
   make kind-down
   ```

> Verification note: `docker` and `kind` are not installed in this environment, so `make kind-up` and `make kind-down` have not been executed here.
