import json
from typing import Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

import access
from sources.smartwatch import bridge

router = APIRouter()

class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        host = websocket.client.host if websocket.client else None
        if not access.may_view(websocket.headers.get("origin"), host):
            return
        self.active_connections.add(websocket)
        print(f"HR-POC: Client verbunden. Gesamt: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            print(f"HR-POC: Client getrennt. Gesamt: {len(self.active_connections)}")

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

@router.websocket("/ws/heartrate")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if not bridge.pairing_required:
                await manager.broadcast(data, sender=websocket)
            try:
                bridge.handle_legacy(websocket.client.host if websocket.client else "", json.loads(data))
            except (ValueError, TypeError, AttributeError):
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
