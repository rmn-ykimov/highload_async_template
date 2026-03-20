#!/bin/sh

until cd /app/backend
do
    echo "Waiting for server volume..."
done

# run 4 workers
celery -A backend worker --loglevel=info --concurrency 4 -E