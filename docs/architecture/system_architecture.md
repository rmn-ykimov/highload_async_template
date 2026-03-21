# System Architecture

## Overview

Highload Async Template is a Django-based backend service demonstrating production-grade async architecture with dual REST and GraphQL APIs, Celery task processing with full state machine, and Kubernetes-native deployment.

---

## Component Diagram

```mermaid
flowchart LR
    Client((Client))

    subgraph "API Layer"
        Nginx[Nginx :80]
        Django["Django :8000\n(Gunicorn)"]
    end

    subgraph "APIs"
        REST["/assignments/\nREST API (DRF)"]
        GQL["/graphql/\nGraphQL (Strawberry)"]
    end

    subgraph "Async Processing"
        Redis[(Redis :6379\nCelery Broker)]
        Worker["Celery Worker\n(HPA: 1→5 pods)"]
    end

    subgraph "Storage"
        Postgres[(PostgreSQL :5432\nStatefulSet + PVC)]
    end

    Client --> Nginx --> Django
    Django --> REST
    Django --> GQL
    Django --> Redis
    Django --> Postgres
    Worker --> Redis
    Worker --> Postgres
```

---

## Assignment State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING : POST /assignments/
    PENDING --> PROCESSING : Celery task starts
    PROCESSING --> COMPLETED : Sum calculated
    PROCESSING --> FAILED : Exception raised
    FAILED --> PROCESSING : Retry (max 3, exponential backoff)
    COMPLETED --> [*]
    FAILED --> [*] : Max retries exceeded
```

---

## Kubernetes Architecture

```mermaid
flowchart TB
    subgraph "Kubernetes Cluster (minikube)"
        Ingress[app-ingress\nIngress]

        subgraph "server Deployment (2 replicas)"
            S1[server pod 1]
            S2[server pod 2]
        end

        subgraph "worker Deployment (HPA)"
            W1[worker pod 1]
            Wn[worker pod N ≤ 5]
        end

        HPA[HorizontalPodAutoscaler\nCPU > 70% → scale up]

        Redis[redis\nDeployment]
        Postgres[postgres\nStatefulSet]
        PVC[(PVC\n1Gi)]

        ConfigMap[ConfigMap\napp-config]
        Secret[Secret\napp-secret]
    end

    Client((Client)) --> Ingress --> S1 & S2
    S1 & S2 --> Redis
    S1 & S2 --> Postgres
    W1 & Wn --> Redis
    W1 & Wn --> Postgres
    Postgres --- PVC
    HPA -. scales .-> W1 & Wn
    ConfigMap -. env .-> S1 & S2 & W1 & Wn
    Secret -. secrets .-> S1 & S2 & W1 & Wn
```

---

## Data Flow

1. **Client** sends `POST /assignments/` (REST or GraphQL mutation)
2. **Django** creates `Assignment` record with `status=PENDING`
3. **Django** enqueues Celery task via Redis (inside `transaction.on_commit`)
4. **Celery worker** picks up task → sets `status=PROCESSING`
5. **Worker** calculates `sum` → sets `status=COMPLETED` (or `FAILED` on error)
6. **Client** polls `GET /assignments/{id}/` to check result

---

## Technology Decisions

| Decision | Choice | Reason |
|---|---|---|
| Package manager | `uv` | 3-5x faster than pip, reproducible via `uv.lock` |
| GraphQL | Strawberry | Type-safe, integrates natively with Django |
| Task queue | Celery + Redis | Proven at scale, supports retries & routing |
| DB in K8s | StatefulSet | Stable network identity, persistent volume |
| Worker scaling | HPA on CPU | Natural signal for queue congestion |
| Image tags | `latest` (local) | Registry-based tagging in production |
