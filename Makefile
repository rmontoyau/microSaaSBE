.DEFAULT_GOAL := help

PYTHON := /home/rudy/Documentos/proyectos/microSaaSBE/.venv/bin/python

help:
	@echo "Comandos disponibles:"
	@echo "  make test         - Ejecuta pytest con el Python del .venv"
	@echo "  make mysql-create   - Crea el contenedor mysql-db"
	@echo "  make mysql-run      - Inicia el contenedor mysql-db"
	@echo "  make mysql-stop     - Detiene el contenedor mysql-db"
	@echo "  make mysqsl-remove  - Elimina el contenedor mysql-db"
	@echo "  make container-list - Lista los contenedores (compatibilidad)"
	@echo "  make docker-containers - Lista los contenedores"
	@echo "  make docker-volumes - Lista los volumenes"
	@echo "  make alembic-create message=create_users_table - Crea una migration nueva"
	@echo "  make alembic-upgrade - Ejecuta alembic upgrade head"
	@echo "  make alembic-downgrade revision=-1 - Ejecuta alembic downgrade"

test:
	$(PYTHON) -m pytest tests/

mysql-create:
	docker run -d \
	--name mysql-db \
	-e MYSQL_ROOT_PASSWORD=root \
	-e MYSQL_DATABASE=saas_local \
	-e MYSQL_USER=saas_user \
	-e MYSQL_PASSWORD=saas_pass \
	-p 3306:3306 \
	-v mysql-data:/var/lib/mysql \
	mysql:8.0

mysql-run:
	docker start mysql-db

mysql-stop:
	docker stop mysql-db

mysqsl-remove:
	docker rm -f mysql-db

container-list:
	docker ps -a

docker-containers:
	docker ps -a

docker-volumes:
	docker volume ls

alembic-create:
	alembic revision --autogenerate -m "$(message)"

alembic-upgrade:
	alembic upgrade head

alembic-downgrade:
	alembic downgrade $(revision)