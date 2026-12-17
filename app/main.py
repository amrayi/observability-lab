import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

# Connection settings come from the PG* environment variables
pool = ConnectionPool(
    kwargs={"row_factory": dict_row, "connect_timeout": 3},
    check=ConnectionPool.check_connection,
    timeout=3,
    open=False,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    yield
    pool.close()


app = FastAPI(title="Tasks API", lifespan=lifespan)


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with pool.connection() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503, detail="database unavailable")
    return {"status": "ready"}


@app.get("/tasks")
def list_tasks():
    with pool.connection() as conn:
        return conn.execute("SELECT * FROM tasks ORDER BY id").fetchall()


@app.post("/tasks", status_code=201)
def create_task(task: TaskIn):
    with pool.connection() as conn:
        return conn.execute(
            "INSERT INTO tasks (title) VALUES (%s) RETURNING *", (task.title,)
        ).fetchone()
