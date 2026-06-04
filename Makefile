mysql-create:
	docker run -d \
	--name mysql-db \
	-e MYSQL_ROOT_PASSWORD=root \
	-e MYSQL_DATABASE=saas_local \
	-e MYSQL_USER=saas_user \
	-e MYSQL_PASSWORD=saas_pass \
	-p 3306:3306 \
	-v mysql-data:/var/lib/mysql \
	mysql:8

mysql-run:
	docker start mysql-db

mysql-stop:
	docker stop mysql-db

mysqsl-remove:
	docker rm -f mysql-db

container-list:
	docker ps -a