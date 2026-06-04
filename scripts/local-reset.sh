#!/bin/bash
set -e

echo "==> Bajando contenedores y borrando volúmenes..."
docker compose down -v

echo "==> Levantando de nuevo..."
docker compose up -d

echo "==> Esperando DB..."
./scripts/wait-for-it.sh localhost:3306 --timeout=30

echo "==> Corriendo migraciones..."
docker compose exec api alembic upgrade head

echo "==> Reset completo."