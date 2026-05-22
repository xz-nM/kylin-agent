from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio
import psutil

router = APIRouter()


@router.websocket("/ws/monitor")
async def websocket_monitor(websocket: WebSocket):

    await websocket.accept()

    try:

        while True:

            data = {
                "cpu": psutil.cpu_percent(),
                "memory": psutil.virtual_memory().percent,
                "disk": psutil.disk_usage("/").percent
            }

            await websocket.send_json(data)

            await asyncio.sleep(2)

    except WebSocketDisconnect:

        print("客户端已断开连接")