from fastapi import FastAPI, Depends, WebSocket
from app.routers import tasks, users, admin
from app.websocket.room_manager import manager
from app.dependencies import get_storage
from app.storage import get_storage as _get_storage

app = FastAPI(title="Task Manager API")

# Подключение роутеров
app.include_router(tasks.router)
app.include_router(users.router)
app.include_router(admin.router)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/rooms/{room_id}/users")
async def get_room_users(room_id: str):
    return {"room_id": room_id, "users": manager.get_users(room_id)}


@app.websocket("/ws/rooms/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str):
    username = websocket.query_params.get("username")

    if not username or not username.strip():
        await websocket.close(code=1008)
        return

    username = username.strip()

    await manager.connect(room_id, username, websocket)

    try:
        while True:
            data = await websocket.receive_json()

            if data.get("type") == "message":
                text = data.get("text", "")

                if len(text) > 300:
                    await websocket.send_json({
                        "type": "error",
                        "detail": "Message is too long"
                    })
                else:
                    await manager.broadcast(room_id, {
                        "type": "message",
                        "room_id": room_id,
                        "username": username,
                        "text": text
                    })
    except Exception:
        await manager.disconnect(room_id, username, websocket)