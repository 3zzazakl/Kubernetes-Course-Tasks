#!/bin/bash
set -e

ordinal="${HOSTNAME##*-}"
server_id=$((2 + ordinal))

cat > /etc/mysql/conf.d/replica.cnf <<CNF
[mysqld]
skip_name_resolve=ON
server_id=${server_id}
relay_log=relay-bin
read_only=ON
super_read_only=ON
gtid_mode=ON
enforce_gtid_consistency=ON
log_replica_updates=ON
CNF

docker-entrypoint.sh mysqld &
mysql_pid=$!

until mysqladmin ping -h 127.0.0.1 -uroot \
  -p"${MYSQL_ROOT_PASSWORD}" --silent 2>/dev/null; do
  if ! kill -0 "$mysql_pid" 2>/dev/null; then
    wait "$mysql_pid"
    exit 1
  fi
  sleep 3
done

mysql -uroot -p"${MYSQL_ROOT_PASSWORD}" <<SQL
STOP REPLICA;
CHANGE REPLICATION SOURCE TO
  SOURCE_HOST='${MYSQL_SOURCE_HOST}',
  SOURCE_PORT=3306,
  SOURCE_USER='${MYSQL_REPLICATION_USER}',
  SOURCE_PASSWORD='${MYSQL_REPLICATION_PASSWORD}',
  SOURCE_AUTO_POSITION=1,
  GET_SOURCE_PUBLIC_KEY=1;
START REPLICA;
SQL

wait "$mysql_pid"
