# 🎮 Game Server Ops

Simulación de la infraestructura backend de un servidor de MMORPG en la nube: jugadores conectándose y su **Poder de Combate (CP)**, contenerizada, orquestada, monitoreada y desplegada con las mismas herramientas que usaría un equipo real de Cloud & DevOps para un juego masivo.

Proyecto construido como preparación para un rol de **Junior Cloud & DevOps Architect** en la industria de videojuegos.

## Arquitectura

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

- **game-api**: microservicio Python/FastAPI que registra jugadores y su CP en un *sorted set* de Redis (permite leaderboards O(log N), igual que en un juego real).
- **Redis**: almacenamiento en memoria de baja latencia — simula el registro de CP mencionado en la vacante.
- **Prometheus**: recolecta métricas de requests, latencia y jugadores conectados.
- **Grafana**: visualiza esas métricas en dashboards.
- **Kubernetes**: orquesta la app con 2+ réplicas, health checks y autoescalado (HPA).
- **Terraform**: define esa misma infraestructura como código (provider Docker localmente; el mismo patrón aplica 1:1 a `aws_eks_cluster`/`google_container_cluster` en un cloud real).
- **GitHub Actions**: valida con pruebas automáticas y construye la imagen en cada push.

## Cómo correrlo localmente

```bash
# Opción A: Docker Compose (todo el stack)
docker compose up --build
# API:        http://localhost:8000/docs
# Prometheus: http://localhost:9090
# Grafana:    http://localhost:3000 (admin/admin)

# Opción B: Terraform (infraestructura como código)
cd terraform
terraform init
terraform apply

# Opción C: Kubernetes (con minikube o kind)
minikube start
docker build -t game-server-ops:latest .
minikube image load game-server-ops:latest
kubectl apply -f k8s/
kubectl get pods -w
```

## Probar la API

```bash
curl -X POST localhost:8000/players/connect -H "Content-Type: application/json" -d '{"name":"Sophi"}'
curl -X POST "localhost:8000/simulate/load?n=100"
curl localhost:8000/players/leaderboard
```

## Pruebas

```bash
pip install -r app/requirements.txt fakeredis pytest httpx
pytest tests/ -v
```

## Glosario rápido (para la entrevista)

| Concepto | En este proyecto |
|---|---|
| **Contenedor** | Empaqueta la app + sus dependencias en una unidad portable (`Dockerfile`) |
| **Imagen ligera** | `python:3.12-slim`, usuario no-root, capas cacheadas |
| **Pod** | Unidad mínima desplegable en K8s; aquí corre 1 contenedor de `game-api` |
| **Deployment** | Declara cuántas réplicas quiero y cómo actualizarlas sin downtime |
| **Service** | IP estable + balanceo de carga entre pods (`ClusterIP` interno, `LoadBalancer` externo) |
| **HPA (autoscaling)** | Agrega pods automáticamente si sube el uso de CPU — la "escalabilidad automática" de la vacante |
| **IaC (Terraform)** | Infraestructura definida en código versionable, reproducible con `plan`/`apply` |
| **CI/CD** | Cada push corre pruebas y construye la imagen automáticamente (GitHub Actions) |
| **Observabilidad** | Prometheus recolecta métricas → Grafana las visualiza → alertas ante anomalías |
| **Liveness/Readiness probe** | K8s reinicia pods caídos y no les envía tráfico hasta que estén listos |

## Roadmap (próximos pasos si se lleva a producción)

- Desplegar en EKS/GKE real en lugar de clúster local
- Publicar imágenes en Amazon ECR / Docker Hub desde el pipeline
- Agregar Ansible para configuración de nodos
- Integrar Agones para gestión de servidores de juego dedicados
