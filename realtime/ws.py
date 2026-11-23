from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from realtime.ws_manager import manager

router = APIRouter()


@router.websocket("")
async def ws_endpoint(ws: WebSocket, name: str = ""):
    name = name.strip()[:20]

    if not name:
        await ws.accept()
        await ws.close(code=4000, reason="A name is required")
        return

    if not await manager.connect(ws, name):
        return

    try:
        while True:
            message = await ws.receive_json()

            if not isinstance(message, dict):
                continue

            kind = message.get("type")

            if kind == "chat":
                text = str(message.get("text", "")).strip()

                if text:
                    text = text[:500]

                    await manager.broadcast_json({
                        "type": "chat",
                        "name": name,
                        "text": text,
                    })

            elif kind == "start":
                await manager.broadcast_json({
                    "type": "start",
                })

    except WebSocketDisconnect:
        pass

    finally:
        await manager.disconnect(ws)
