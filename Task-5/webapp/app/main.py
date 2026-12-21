"""Task-3 WebApp API: writes go to mysql-write; reads go to mysql-read."""
import os
import socket
from pathlib import Path

import pymysql
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_VERSION = os.getenv("APP_VERSION", "task5-v4")
APP_TITLE = os.getenv("APP_TITLE", "WebApp")
APP_ENV = os.getenv("APP_ENV", "dev")
WRITE_HOST = os.getenv("MYSQL_WRITE_HOST", "mysql-write")
READ_HOST = os.getenv("MYSQL_READ_HOST", "mysql-read")
DB_PORT = int(os.getenv("MYSQL_PORT", "3306"))
DB_NAME = os.getenv("MYSQL_DATABASE", "webapp")
DB_USER = os.getenv("MYSQL_USER", "webapp")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "webapp123")
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="WebApp API", version=APP_VERSION)


class MessageIn(BaseModel):
    author: str = Field(min_length=1, max_length=50)
    content: str = Field(min_length=1, max_length=255)


def connect(host: str):
    return pymysql.connect(
        host=host, port=DB_PORT, user=DB_USER, password=DB_PASSWORD,
        database=DB_NAME, connect_timeout=5, read_timeout=5, write_timeout=5,
        autocommit=True, cursorclass=pymysql.cursors.DictCursor,
    )


@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}


@app.get("/ready")
def ready():
    try:
        with connect(READ_HOST) as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        return {"status": "ready", "version": APP_VERSION}
    except pymysql.MySQLError:
        raise HTTPException(status_code=503, detail="read database unavailable")


@app.get("/api/info")
def info():
    result = {
        "pod": socket.gethostname(), "version": APP_VERSION,
        "title": APP_TITLE, "environment": APP_ENV,
        "write_db_host": WRITE_HOST, "read_db_host": READ_HOST,
    }
    try:
        with connect(READ_HOST) as conn, conn.cursor() as cur:
            cur.execute("SELECT @@hostname AS server, @@read_only AS read_only")
            result["read_database"] = cur.fetchone()
        with connect(WRITE_HOST) as conn, conn.cursor() as cur:
            cur.execute("SELECT @@hostname AS server, @@read_only AS read_only")
            result["write_database"] = cur.fetchone()
    except pymysql.MySQLError as err:
        result["database_error"] = str(err)
    return result


@app.get("/api/messages")
def list_messages(limit: int = Query(20, ge=1, le=100)):
    try:
        with connect(READ_HOST) as conn, conn.cursor() as cur:
            cur.execute("SELECT @@hostname AS server")
            server = cur.fetchone()["server"]
            cur.execute(
                "SELECT id, author, content, created_at FROM messages "
                "ORDER BY id DESC LIMIT %s", (limit,)
            )
            rows = cur.fetchall()
    except pymysql.MySQLError as err:
        raise HTTPException(status_code=503, detail=f"read database unavailable: {err}")
    return {"served_by": server, "read_from": READ_HOST, "messages": rows}


@app.post("/api/messages", status_code=201)
def create_message(message: MessageIn):
    try:
        with connect(WRITE_HOST) as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO messages (author, content) VALUES (%s, %s)",
                (message.author, message.content),
            )
            new_id = cur.lastrowid
            cur.execute("SELECT @@hostname AS server")
            server = cur.fetchone()["server"]
    except pymysql.MySQLError as err:
        raise HTTPException(status_code=503, detail=f"write database unavailable: {err}")
    return {"id": new_id, "written_to": server, "write_host": WRITE_HOST}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="website")
