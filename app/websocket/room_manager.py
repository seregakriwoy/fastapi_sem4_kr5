from typing import Dict
from fastapi import WebSocket


class RoomManager:
    def __init__(self):
        self._rooms: Dict[str, Dict[str, WebSocket]] = {}

    async def connect(self, room_id: str, username: str, websocket: WebSocket):
        await websocket.accept()

        if room_id not in self._rooms:
            self._rooms[room_id] = {}

        self._rooms[room_id][username] = websocket

        await self.broadcast(room_id, {
            "type": "system",
            "message": f"{username} joined the room"
        })

    async def disconnect(self, room_id: str, username: str, websocket: WebSocket):
        if room_id in self._rooms:
            if username in self._rooms[room_id]:
                del self._rooms[room_id][username]

                await self.broadcast(room_id, {
                    "type": "system",
                    "message": f"{username} left the room"
                })

            if not self._rooms[room_id]:
                del self._rooms[room_id]

    async def broadcast(self, room_id: str, payload: dict):
        if room_id in self._rooms:
            for username, websocket in self._rooms[room_id].items():
                try:
                    await websocket.send_json(payload)
                except Exception:
                    pass

    def get_users(self, room_id: str) -> list:
        if room_id in self._rooms:
            return list(self._rooms[room_id].keys())
        return []


manager = RoomManager()