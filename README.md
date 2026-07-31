# 🎮 Game Server Ops

A simulated MMORPG backend infrastructure: players connecting and their
**Combat Power (CP)**, containerized, orchestrated, monitored, and deployed
with the same tooling a real Cloud & DevOps team would use for a massive
online game.

Built as hands-on preparation for a **Junior Cloud & DevOps Architect** role
in the gaming industry.

## Architecture

```
┌─────────────┐      ┌──────────────┐      ┌───────────┐
│   Cliente   │─────▶│  game-api    │─────▶│   Redis   │
│ (jugador)   │      │  (FastAPI)   │      │ (CP + LB) │
└─────────────┘      └──────┬───────┘      └───────────┘
                             │ /metrics
                             ▼
                      ┌──────────────┐      ┌───────────┐
                      │  Prometheus  │─────▶│  Grafana  │
                      └──────────────┘      └───────────┘
```

- **game-api**: Python/FastAPI microservice that registers players and their
  CP in a Redis sorted set (O(log N) leaderboard reads, the same pattern a
  real game backend would use).
- **Redis**: low-latency in-memory store — simulates the CP registry
  mentioned in the job posting.
- **Prometheus**: scrapes request count, latency, and connected-player
  metrics.
- **Grafana**: visualizes those metrics on dashboards.
- **Kubernetes**: orchestrates the app with 2+ replicas, health probes, and
  horizontal autoscaling (HPA).
- **Terraform**: defines that same infrastructure as code (Docker provider
  locally; the same pattern maps 1:1 to `aws_eks_cluster` /
  `google_container_cluster` in a real cloud environment).
- **GitHub Actions**: runs automated tests and builds the image on every
  push; builds tagged with a SemVer version on release.

## Security & production-readiness decisions

- **Single internal network** (`backend-network`): every service talks to
  every other service through it. Only `game-api` — the one service that
  actually needs to face the outside world — publishes a port on the host.
  Redis, Prometheus, and Grafana are reachable only from inside the network,
  matching how you'd run this behind a VPN/ingress with auth in production.
- **`docker-compose.override.yml`**: Compose merges this file automatically
  and is meant for local development only. It exposes Prometheus/Grafana
  ports for local inspection without touching the base, production-like
  compose file.
- **No hardcoded secrets**: `GF_SECURITY_ADMIN_PASSWORD` is read from a
  `.env` file (see `.env.example`) via `${GRAFANA_ADMIN_PASSWORD}`, never
  committed to version control.
- **Pinned image versions**: every third-party image uses an explicit
  version (e.g. `redis:7.4.0-alpine3.20`), never `latest`, for reproducible
  builds.
- **Persistent volumes**: Redis (`--appendonly yes`), Prometheus, and
  Grafana all mount named volumes so data survives container restarts.
- **Resource limits**: Redis, Prometheus, and Grafana have CPU/memory limits
  (they're auxiliary services); `game-api` doesn't, since it's the
  request-serving component and shouldn't be artificially throttled in this
  setup.
- **Healthchecks on every service**, feeding Docker's `depends_on:
  condition: service_healthy` so `game-api` only starts once Redis is
  actually ready.
- **Decoupled healthcheck responsibility**: the Dockerfile stays minimal
  (build-time concerns only); the healthcheck itself lives in
  `docker-compose.yml`, since how a service is checked is a runtime/
  orchestration concern, not something the image should hardcode.

## Running it locally

```bash
# Option A: Docker Compose (full stack)
cp .env.example .env   # then edit GRAFANA_ADMIN_PASSWORD
docker compose up --build
# API:        http://localhost:8000/docs
# Prometheus: http://localhost:9090 (local dev only, via override file)
# Grafana:    http://localhost:3000 (local dev only, via override file)

# Option B: Terraform (infrastructure as code)
cd terraform
terraform init
terraform apply

# Option C: Kubernetes (with minikube or kind)
minikube start
docker build -t game-server-ops:1.0.0 .
minikube image load game-server-ops:1.0.0
kubectl apply -f k8s/
kubectl get pods -w
```

## Testing the API

```bash
curl -X POST localhost:8000/players/connect -H "Content-Type: application/json" -d '{"name":"Sophi"}'
curl -X POST "localhost:8000/simulate/load?n=100"
curl localhost:8000/players/leaderboard
```

## Tests

```bash
pip install -r app/requirements.txt fakeredis pytest httpx
pytest tests/ -v
```

## Versioning

This project follows [Semantic Versioning 2.0.0](https://semver.org/):
`MAJOR.MINOR.PATCH`.

- **MAJOR**: incompatible API changes (e.g. removing/renaming an endpoint).
- **MINOR**: new functionality, backward compatible (e.g. a new endpoint).
- **PATCH**: backward-compatible bug fixes.

Releases are tagged as `vX.Y.Z` (e.g. `v1.0.0`), which triggers the CI/CD
pipeline to build an image tagged with that exact version instead of a
commit SHA:

```bash
git tag -a v1.0.0 -m "Release 1.0.0: initial infrastructure"
git push origin v1.0.0
```

## Quick glossary (for the interview)

| Concept | In this project |
|---|---|
| **Container** | Packages the app + its dependencies into a portable unit (`Dockerfile`) |
| **Lightweight image** | `python:3.12.7-slim-bookworm`, non-root user, cached layers |
| **Pod** | Smallest deployable unit in K8s; here it runs one `game-api` container |
| **Deployment** | Declares how many replicas I want and how to roll them out with zero downtime |
| **Service** | Stable IP + load balancing across pods (internal `ClusterIP` for Redis, external `LoadBalancer` for game-api) |
| **HPA (autoscaling)** | Automatically adds pods when CPU usage rises — the "automatic scalability" mentioned in the job posting |
| **IaC (Terraform)** | Infrastructure defined as versioned, reproducible code (`plan`/`apply`) |
| **CI/CD** | Every push runs tests and builds the image automatically (GitHub Actions); tagged releases follow SemVer |
| **Observability** | Prometheus collects metrics → Grafana visualizes them → alerts on anomalies |
| **Liveness/Readiness probe** | K8s restarts crashed pods and won't route traffic to a pod until it's ready |
| **Least-exposure networking** | Only the public-facing service is published; everything else talks over an internal network |

## Roadmap (next steps for a production deployment)

- Deploy to a real EKS/GKE cluster instead of a local cluster
- Publish images to Amazon ECR / Docker Hub from the pipeline on tagged releases
- Add Ansible for node configuration
- Integrate Agones for dedicated game server management
- Add Loki for centralized logging alongside Prometheus/Grafana (LGTM stack)