# Observability Lab — Incident Runbook

This runbook documents how to diagnose and mitigate common failure scenarios in the Tasks API stack.

---

## 1. `PostgresDown` (Critical)

### Symptoms
- Alert `PostgresDown` is firing (`pg_up == 0` for > 30s).
- `GET /health` returns `200 OK`, while `GET /ready` returns `503 Service Unavailable`.
- `GET /tasks` and `POST /tasks` fail with `500` errors.

### Diagnosis
1. Check container status:
   ```bash
   docker compose ps db
   ```
2. Inspect PostgreSQL logs in Grafana Explore (Loki):
   ```logql
   {service="db"}
   ```
   Or via CLI:
   ```bash
   docker compose logs --tail=50 db
   ```
3. Verify exporter metric in Prometheus:
   ```promql
   pg_up
   ```

### Mitigation
- Restart the database container:
  ```bash
  docker compose start db
  ```
- Wait for `db` health check to turn `healthy`, then verify:
  ```bash
  curl -i http://localhost:8000/ready
  ```

---

## 2. `ApiDown` (Critical)

### Symptoms
- Alert `ApiDown` is firing (`up{job="api"} == 0` for > 30s).
- Requests to `http://localhost:8000/health` fail to connect.

### Diagnosis
1. Check container state and exit code:
   ```bash
   docker compose ps api
   docker compose logs --tail=50 api
   ```
2. Query recent API logs in Loki:
   ```logql
   {service="api"}
   ```

### Mitigation
- Restart the API container:
  ```bash
  docker compose up -d api
  ```
- Confirm recovery via `curl -i http://localhost:8000/health` and Prometheus target status.

---

## 3. `HighLatencyP95` (Warning)

### Symptoms
- Alert `HighLatencyP95` is firing (95th percentile HTTP latency > 0.5s for > 1m).
- Grafana panel **HTTP Latency p95** spikes.

### Diagnosis
1. Identify which endpoint is slow in Prometheus:
   ```promql
   histogram_quantile(0.95, sum by (le, path) (rate(http_request_duration_seconds_bucket[5m])))
   ```
2. Check if database connections are saturated:
   ```promql
   pg_stat_database_numbackends{datname="tasks"}
   ```
3. Check API logs in Loki for slow endpoints or timeouts:
   ```logql
   {service="api"} |= "500" or {service="api"} |= "/debug/slow"
   ```

### Mitigation
- Stop abusive traffic or disable debug endpoints (`ENABLE_DEBUG_ENDPOINTS=false`).
- Check slow SQL queries or connection pool exhaustion in PostgreSQL.

---

## 4. High Container CPU Usage

### Symptoms
- API latency increases and container CPU utilization spikes in cAdvisor metrics.

### Diagnosis
1. Check per-container CPU usage in Prometheus:
   ```promql
   sum by (name) (rate(container_cpu_usage_seconds_total{name=~"observability-lab.*"}[1m]))
   ```
2. Check host CPU load via `node_exporter`:
   ```promql
   100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[1m])) * 100)
   ```
3. Correlate with incoming request spikes or `/debug/cpu` calls in Loki (`{service="api"}`).

### Mitigation
- Identify and throttle the expensive endpoint or runaway loop.
- If legitimate load, scale replicas or add CPU resource limits in `compose.yaml`.
