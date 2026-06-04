#!/bin/bash
set -e

echo "==> Copiando .env.local de ejemplo..."
cp .env.local.example .env.local

echo "==> Construyendo imágenes..."
docker compose build

echo "==> Levantando servicios..."
docker compose up -d

echo "==> Esperando que DB esté lista..."
./scripts/wait-for-it.sh localhost:3306 --timeout=30

echo "==> Corriendo migraciones..."
docker compose exec api alembic upgrade head

echo "==> Listo."
echo "    API:     http://localhost:8000"
echo "    Docs:    http://localhost:8000/docs"
echo "    Mailhog: http://localhost:8025"