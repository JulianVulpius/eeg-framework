import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import access
from sockets import next_text
from sources.smartwatch import bridge, connection_numbers

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        if not access.may_view(websocket.headers.get("origin"), access.client_host(websocket)):
            return
        self.active_connections.add(websocket)
        print(f"[HEARTRATE] page or device connected, {len(self.active_connections)} in total")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print(f"[HEARTRATE] page or device disconnected, {len(self.active_connections)} left")

    async def broadcast(self, message: str, sender: WebSocket | None = None):
        dead = []
        for connection in list(self.active_connections):
            if connection != sender:
                try:
                    await connection.send_text(message)
                except Exception:
                    dead.append(connection)
        for connection in dead:
            self.disconnect(connection)


manager = ConnectionManager()


def _parsed(data: str):
    try:
        return json.loads(data)
    except ValueError:
        return None


def _with_sender(message, data: str, number: int) -> str:
    return json.dumps({**message, "sender": number}) if isinstance(message, dict) else data


@router.websocket("/ws/heartrate")
async def websocket_endpoint(websocket: WebSocket):
    if access.is_foreign_page(websocket.headers.get("origin")):
        await websocket.close(code=1008)
        return
    await manager.connect(websocket)
    number = next(connection_numbers)
    try:
        while True:
            data = await next_text(websocket)
            message = _parsed(data)
            if not bridge.pairing_required:
                await manager.broadcast(_with_sender(message, data, number), sender=websocket)
            try:
                bridge.handle_legacy(access.client_host(websocket) or "", message)
            except (ValueError, TypeError, AttributeError):
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
