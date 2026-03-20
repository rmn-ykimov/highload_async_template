# System architecture diagram

```mermaid
flowchart LR
    Cloud((cloud))
    Nginx[nginx port:80]
    Django[Django port:8000]
    Redis[(redis port:6379)]
    Postgres[(postgres port:5432)]
    Celery[celery]

    Cloud --> Nginx
    Nginx --> Django
    Django --> Redis
    Django --> Postgres
    Celery --> Redis
    Celery --> Postgres

    linkStyle 0,1,2,3,4,5 stroke:#333,stroke-width:1px,fill:none,marker:none;
```
