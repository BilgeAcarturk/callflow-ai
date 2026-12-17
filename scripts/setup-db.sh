
#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "Starting PostgreSQL..."
docker compose up -d

echo "Waiting for PostgreSQL..."

until docker exec callflow-db \
  pg_isready -U callflow -d callflow_ai \
  >/dev/null 2>&1; do
    sleep 1
done

echo "Checking test database..."

EXISTS=$(docker exec callflow-db \
  psql -U callflow -d postgres -tAc \
  "SELECT 1 FROM pg_database WHERE datname='callflow_ai_test'")

if [[ "$EXISTS" != "1" ]]; then
    docker exec callflow-db \
      psql -U callflow -d postgres \
      -c "CREATE DATABASE callflow_ai_test;"
    echo "Test database created."
else
    echo "Test database already exists."
fi

echo "Database setup complete."
