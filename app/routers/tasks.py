from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from app.schemas import TaskCreate, TaskStatusUpdate, TaskStatus
from app.dependencies import get_current_user, get_storage, User
from app.storage import TaskStorage

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", status_code=201)
async def create_task(
        task_data: TaskCreate,
        current_user: User = Depends(get_current_user),
        storage: TaskStorage = Depends(get_storage)
):
    task = storage.create(task_data.model_dump(), current_user.id)
    return task


@router.get("/")
async def get_user_tasks(
        status: Optional[str] = Query(None),
        min_priority: Optional[int] = Query(None),
        current_user: User = Depends(get_current_user),
        storage: TaskStorage = Depends(get_storage)
):
    if status and status not in [s.value for s in TaskStatus]:
        raise HTTPException(status_code=422, detail="Invalid status")

    tasks = storage.get_user_tasks(
        current_user.id,
        status=status,
        min_priority=min_priority
    )
    return tasks


@router.get("/{task_id}")
async def get_task(
        task_id: int,
        current_user: User = Depends(get_current_user),
        storage: TaskStorage = Depends(get_storage)
):
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}/status")
async def update_task_status(
        task_id: int,
        status_update: TaskStatusUpdate,
        current_user: User = Depends(get_current_user),
        storage: TaskStorage = Depends(get_storage)
):
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")

    updated = storage.update_status(task_id, status_update.status)
    return updated


@router.delete("/{task_id}", status_code=204)
async def delete_task(
        task_id: int,
        current_user: User = Depends(get_current_user),
        storage: TaskStorage = Depends(get_storage)
):
    task = storage.get_by_id(task_id)
    if not task or task.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Task not found")

    storage.delete(task_id)