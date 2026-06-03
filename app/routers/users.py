from fastapi import APIRouter, Depends, HTTPException
from app.dependencies import get_current_user, User
from app.storage import get_storage, TaskStorage

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/{user_id}")
async def get_user_by_id(
    user_id: int,
    current_user: User = Depends(get_current_user),
    storage: TaskStorage = Depends(get_storage)
):
    # В реальном приложении здесь была бы база пользователей
    # Для демонстрации возвращаем базовую информацию
    return {"id": user_id, "role": "user"}