# Observability Lab

A local end-to-end observability stack built around a **FastAPI + PostgreSQL** Tasks API, featuring RED metrics, infrastructure/database exporters, provisioned Grafana dashboards, Prometheus alerting with Alertmanager, centralized logging with Loki & Grafana Alloy, fault-injection scenarios, an incident runbook, and GitHub Actions CI.

---

## Architecture

```mermaid
flowchart LR
    Client([Client / curl]) --> API[FastAPI Tasks API :8000]
    API --> DB[(PostgreSQL 18)]

    subgraph Metrics
        API -- "/metrics" --> Prom[Prometheus :9090]
        PGExp[postgres_exporter] --> DB
        PGExp --> Prom
        NodeExp[node_exporter] --> Prom
        cAdv[cAdvisor] --> Prom
    end

    subgraph Alerting
        Prom -- "Alert Rules" --> AM[Alertmanager :9093]
        AM -- "SMTP" --> Mailpit[Mailpit :8025]
    end

    subgraph Logging
        Docker[(Docker Logs)] --> Alloy[Grafana Alloy]
        Alloy --> Loki[Loki :3100]
    end

    Prom --> Grafana[Grafana :3000]
    Loki --> Grafana
```

---

## Tech Stack & Services

| Service | Image / Tech | Local Port | Purpose |
|---|---|---|---|
| **Tasks API** | Python 3.13 / FastAPI | `127.0.0.1:8000` | REST API with `/health`, `/ready`, `/metrics`, and `/tasks` |
| **PostgreSQL** | `postgres:18.7-alpine` | internal `5432` | Persistent task storage |
| **Prometheus** | `prom/prometheus:v3.2.1` | `127.0.0.1:9090` | Metrics scraping & alert rule evaluation |
| **Alertmanager** | `prom/alertmanager:v0.28.1` | `127.0.0.1:9093` | Alert routing, grouping, and deduplication |
| **Mailpit** | `axllent/mailpit:v1.22.3` | `127.0.0.1:8025` | Local SMTP sink & web UI for alert emails |
| **Loki** | `grafana/loki:3.4.2` | `127.0.0.1:3100` | Centralized log aggregation |
| **Grafana Alloy** | `grafana/alloy:v1.7.5` | internal | Container log collection via Docker socket |
| **Grafana** | `grafana/grafana:11.5.2` | `127.0.0.1:3000` | Provisioned dashboards & log exploration |
| **Exporters** | `node_exporter`, `cAdvisor`, `postgres_exporter` | internal | Host, container, and database metrics |

---

## Quick Start

1. **Clone the repository and create `.env`:**
   ```bash
   git clone [https://github.com/amrayi/observability-lab.git](https://github.com/YOUR_USERNAME/observability-lab.git)
   cd observability-lab
   cp .env.example .env
   ```
   *(Update the passwords in `.env` before running.)*

2. **Start the full stack:**
   ```bash
   docker compose up -d --build
   docker compose ps
   ```

3. **Verify the API:**
   ```bash
   curl -i http://localhost:8000/health
   curl -i http://localhost:8000/ready
   curl -i -X POST http://localhost:8000/tasks \
     -H 'Content-Type: application/json' \
     -d '{"title":"first task"}'
   curl -s http://localhost:8000/tasks
   ```

4. **Open the UIs:**
   - **Grafana:** `http://localhost:3000` (credentials from `.env`)
   - **Prometheus:** `http://localhost:9090`
   - **Alertmanager:** `http://localhost:9093`
   - **Mailpit:** `http://localhost:8025`

---

## Screenshots

### Grafana — Tasks API RED & Database Dashboard
![Grafana Dashboard](docs/screenshots/grafana-dashboard.png)

### Grafana Explore — Centralized Logs (Loki)
![Loki Logs](docs/screenshots/grafana-loki.png)

### Mailpit — Firing Alert Email
![Mailpit Alert](docs/screenshots/mailpit-alert.png)

---

## Fault Injection & Incident Runbook

Debug endpoints (`/debug/slow` and `/debug/cpu`) are gated behind `ENABLE_DEBUG_ENDPOINTS=true` in `compose.yaml` to simulate latency and CPU spikes safely in local environments.

See **[`docs/RUNBOOK.md`](docs/RUNBOOK.md)** for step-by-step diagnosis (PromQL & LogQL queries) and mitigation procedures for:
- `PostgresDown`
- `ApiDown`
- `HighLatencyP95`
- High container CPU usage

---

## CI Pipeline

GitHub Actions (`.github/workflows/ci.yml`) automatically runs on every push and pull request:
- Validates `compose.yaml` with `docker compose config`
- Validates Prometheus config and alert rules with `promtool`
- Validates Alertmanager config with `amtool`
- Validates Grafana dashboard JSON syntax
- Builds and runs live smoke tests against the API and PostgreSQL
