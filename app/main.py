from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy import ColumnElement, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from . import database, models, schemas
from .database import Base, get_db

SessionDep = Annotated[Session, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Use the current engine so tests can rebind it before startup.
    Base.metadata.create_all(bind=database.engine)
    yield


app = FastAPI(
    title="Task Management API",
    description=(
        "A portfolio REST API for managing tasks. Built with FastAPI + SQLAlchemy. "
        "There is no authentication."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


def _get_task_or_404(db: Session, task_id: int) -> models.Task:
    task = db.scalar(select(models.Task).where(models.Task.id == task_id))
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@app.get("/", tags=["Health"])
def root() -> dict[str, str]:
    return {
        "message": "Task Management API is running",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health", tags=["Health"])
def health_check(db: SessionDep) -> JSONResponse:
    """Liveness plus a database ping (`SELECT 1`)."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "unreachable"},
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "healthy", "database": "ok"},
    )


@app.post(
    "/tasks",
    response_model=schemas.TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tasks"],
)
def create_task(task: schemas.TaskCreate, db: SessionDep) -> models.Task:
    """Create a new task."""
    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.get("/tasks", response_model=schemas.TaskListResponse, tags=["Tasks"])
def list_tasks(
    db: SessionDep,
    completed: bool | None = Query(None, description="Filter by completion status"),
    priority: str | None = Query(None, description="Filter by priority (low/medium/high)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
) -> schemas.TaskListResponse:
    """List tasks with optional filters and pagination.

    Returns a total-count envelope. `offset` in the response is the `skip`
    query parameter. `total` is the number of rows matching the current
    filters, not the size of the current page.
    """
    filters: list[ColumnElement[bool]] = []
    if completed is not None:
        filters.append(models.Task.completed == completed)
    if priority is not None:
        if priority not in ("low", "medium", "high"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="priority must be one of: low, medium, high",
            )
        filters.append(models.Task.priority == priority)

    total = db.scalar(select(func.count()).select_from(models.Task).where(*filters)) or 0
    items = db.scalars(
        select(models.Task)
        .where(*filters)
        .order_by(models.Task.created_at.desc(), models.Task.id.desc())
        .offset(skip)
        .limit(limit)
    ).all()
    return schemas.TaskListResponse(items=items, total=total, limit=limit, offset=skip)


@app.get("/tasks/{task_id}", response_model=schemas.TaskResponse, tags=["Tasks"])
def get_task(task_id: int, db: SessionDep) -> models.Task:
    """Get a single task by ID."""
    return _get_task_or_404(db, task_id)


@app.patch("/tasks/{task_id}", response_model=schemas.TaskResponse, tags=["Tasks"])
def update_task(task_id: int, task_update: schemas.TaskUpdate, db: SessionDep) -> models.Task:
    """Partially update a task."""
    task = _get_task_or_404(db, task_id)

    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Tasks"])
def delete_task(task_id: int, db: SessionDep) -> None:
    """Delete a task."""
    task = _get_task_or_404(db, task_id)
    db.delete(task)
    db.commit()
    return None
