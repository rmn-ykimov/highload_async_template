# Assignment Processing Service

This service provides an API for processing mathematical assignments
asynchronously. It allows users to submit assignments with two numerical terms
and calculates their sum using a background worker.

---

## Features
- REST API for creating and managing assignments
- Asynchronous processing using Celery
- Containerized deployment with Docker

---

## API Endpoints

The service is available at `http://127.0.0.1` when running locally.

### Available endpoints:

- `GET /assignments/` - List all assignments
- `POST /assignments/` - Create new assignment

  ```json
  // Request
  {
    "first_term": "10.50",
    "second_term": "20.50"
  }

  // Initial Response (sum is being calculated)
  {
    "id": 1,
    "first_term": "10.50",
    "second_term": "20.50",
    "sum": null
  }

  // Final Response (after background processing)
  {
    "id": 1,
    "first_term": "10.50",
    "second_term": "20.50",
    "sum": "31.00"
  }
  ```

- `GET /assignments/{id}/` - Get specific assignment details
- `PUT /assignments/{id}/` - Update specific assignment
- `DELETE /assignments/{id}/` - Delete specific assignment

### Data Constraints
- All numerical values must have at most 5 digits in total with 2 decimal
  places
- Example valid values: "123.45", "99.99", "0.01"
- The sum is calculated asynchronously and will be null in the initial response

---

## Running the Service

### Build docker

```
sudo docker-compose build
```

### Start docker

```
sudo docker-compose up
```

### Verify Service
Once started, you can verify the service is running by:
1. Opening `http://127.0.0.1/assignments/` in your browser
2. Or using curl:
```bash
curl http://127.0.0.1/assignments/
```

---

- [Architecture](docs/architecture/system_architecture.md)
