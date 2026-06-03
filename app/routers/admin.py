from fastapi import APIRouter, Depends, HTTPException
from collections import Counter
from app.dependencies import require_admin, get_storage, User
from app.storage import TaskStorage

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
async def get_admin_stats(
        admin_user: User = Depends(require_admin),
        storage: TaskStorage = Depends(get_storage)
):
    all_tasks = storage.get_all_tasks()
    total_tasks = len(all_tasks)
    by_status = Counter(task.status for task in all_tasks)

    return {
        "total_tasks": total_tasks,
        "by_status": dict(by_status)
    }


@router.delete("/tasks/{task_id}", status_code=204)
async def admin_delete_task(
        task_id: int,
        admin_user: User = Depends(require_admin),
        storage: TaskStorage = Depends(get_storage)
):
    if not storage.delete(task_id):
        raise HTTPException(status_code=404, detail="Task not found")