FROM mysql:8.4
ENV APP_DB_NAME=webapp APP_DB_USER=webapp APP_DB_PASSWORD=webapp123
COPY conf/primary.cnf /etc/mysql/conf.d/primary.cnf
COPY initdb/ /docker-entrypoint-initdb.d/
COPY schema/schema.sql /opt/webapp/schema.sql
COPY replica-entrypoint.sh /usr/local/bin/replica-entrypoint.sh
RUN chmod 0755 /usr/local/bin/replica-entrypoint.sh
