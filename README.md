# Highload Async Template

A production-ready Django backend template demonstrating senior-level architecture: asynchronous task processing with a full state machine, dual REST + GraphQL APIs, containerized infrastructure, and CI/CD.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 6, Django REST Framework |
| GraphQL | Strawberry GraphQL |
| Async Queue | Celery + Redis broker |
| Database | PostgreSQL |
| Web Server | Gunicorn + Nginx |
| Package Manager | [uv](https://github.com/astral-sh/uv) |
| Containerization | Docker + Docker Compose |
| Orchestration | Kubernetes (minikube for local) |
| CI/CD | GitHub Actions |
| Linting | Ruff |

---

## Features

- **Dual API**: REST (DRF) and GraphQL (Strawberry) endpoints
- **State machine**: assignments go through `PENDING → PROCESSING → COMPLETED / FAILED`
- **Resilient Celery worker**: retry with exponential backoff, error logging, status tracking
- **Fast Docker builds**: `uv` replaces pip for dependency installation (3-5x faster)
- **CI pipeline**: runs linting and tests on every push via GitHub Actions
- **K8s HPA**: Celery workers auto-scale 1→5 pods under load

---

## Architecture

```mermaid
flowchart LR
    Cloud((Client))
    Nginx[nginx :80]
    Django[Django :8000]
    Redis[(Redis :6379)]
    Postgres[(PostgreSQL :5432)]
    Celery[Celery Worker]

    Cloud --> Nginx --> Django
    Django --> Redis
    Django --> Postgres
    Celery --> Redis
    Celery --> Postgres
```

---

## Running Locally (Docker Compose)

```bash
# 1. Start all services
docker-compose up --build -d

# 2. Apply migrations
docker-compose exec server python backend/manage.py migrate
```

---

## Running in Kubernetes (minikube)

**Prerequisites:** [Docker](https://docs.docker.com/get-docker/) + [minikube](https://minikube.sigs.k8s.io/docs/start/)

```bash
# 1. Start local cluster
minikube start --driver=docker

# 2. Build image and load it into minikube's image store
docker build -f docker/backend/Dockerfile -t highload-async-template-server:latest .
minikube image load highload-async-template-server:latest

# 3. Apply all manifests
kubectl apply -f k8s/

# 4. Wait for all pods to be Running
kubectl get pods --watch

# 5. Run migrations (once all pods are 1/1)
kubectl exec deploy/server -c server -- python backend/manage.py migrate

# 6. Access the API via port-forward
kubectl port-forward service/server-service 8000:8000
# API: http://localhost:8000/assignments/
# GraphQL: http://localhost:8000/graphql/
```

### K8s Resources

| Resource | Type | Purpose |
|---|---|---|
| `postgres` | StatefulSet + PVC | Persistent database with volume |
| `redis` | Deployment | Celery broker |
| `server` | Deployment (2 replicas) | Django + Gunicorn |
| `worker` | Deployment + **HPA** | Celery worker, auto-scales 1→5 pods |
| `app-ingress` | Ingress | Routes external traffic |

The **HorizontalPodAutoscaler** automatically scales Celery workers when CPU usage exceeds 70% — a core highload pattern for queue-based workloads.

---

## REST API

Base URL: `http://127.0.0.1`

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/assignments/` | List all assignments |
| `POST` | `/assignments/` | Create new assignment |
| `GET` | `/assignments/{id}/` | Get assignment by ID |
| `PUT` | `/assignments/{id}/` | Update assignment |
| `DELETE` | `/assignments/{id}/` | Delete assignment |

**Create example:**
```bash
curl -X POST http://127.0.0.1/assignments/ \
  -H "Content-Type: application/json" \
  -d '{"first_term": "10.50", "second_term": "20.50"}'
```

**Response** (immediate):
```json
{"id": 1, "first_term": "10.50", "second_term": "20.50", "sum": null, "status": "PENDING"}
```

**Response** (after Celery processes):
```json
{"id": 1, "first_term": "10.50", "second_term": "20.50", "sum": "31.00", "status": "COMPLETED"}
```

---

## GraphQL API

Interactive GraphiQL explorer: `http://127.0.0.1/graphql/`

**Create assignment (Mutation):**
```graphql
mutation {
  createAssignment(firstTerm: "10.50", secondTerm: "20.50") {
    id
    status
    sum
  }
}
```

**Query all assignments:**
```graphql
query {
  assignments {
    id
    status
    sum
    createdAt
  }
}
```

**Query by ID:**
```graphql
query {
  assignment(id: "1") {
    id
    status
    sum
    errorMessage
  }
}
```

---

## Data Constraints

- Numerical values: max 5 digits total, 2 decimal places (e.g. `"123.45"`)
- `sum` is `null` until the Celery worker processes the task

---

## Running Tests

```bash
cd backend
uv run pytest ../tests/ -v
```

---

- [Architecture Diagram](docs/architecture/system_architecture.md)
