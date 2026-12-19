#!/bin/bash
set -e
if [[ "${MYSQL_REPLICATION_ROLE:-primary}" != "primary" ]]; then
  exit 0
fi
mysql_note "Creating Task-3 application database and replication account"
docker_process_sql <<EOSQL
CREATE DATABASE IF NOT EXISTS \`${APP_DB_NAME}\`;
CREATE USER IF NOT EXISTS '${APP_DB_USER}'@'%' IDENTIFIED BY '${APP_DB_PASSWORD}';
GRANT SELECT, INSERT, UPDATE, DELETE ON \`${APP_DB_NAME}\`.* TO '${APP_DB_USER}'@'%';
CREATE USER IF NOT EXISTS '${MYSQL_REPLICATION_USER}'@'%' IDENTIFIED BY '${MYSQL_REPLICATION_PASSWORD}';
GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO '${MYSQL_REPLICATION_USER}'@'%';
EOSQL
docker_process_sql --database="${APP_DB_NAME}" < /opt/webapp/schema.sql
