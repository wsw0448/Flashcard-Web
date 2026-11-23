from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.clients: dict[WebSocket, str] = {}

    def player_names(self) -> list[str]:
        return list(self.clients.values())

    async def connect(self, ws: WebSocket, name: str) -> bool:
        await ws.accept()

        if name.lower() in (n.lower() for n in self.player_names()):
            await ws.close(code=4001, reason="Name already taken")
            return False

        self.clients[ws] = name
        await self.broadcast_players()

        return True

    async def disconnect(self, ws: WebSocket):
        if self.clients.pop(ws, None) is not None:
            await self.broadcast_players()

    async def broadcast_players(self):
        await self.broadcast_json({
            "type": "players",
            "players": self.player_names(),
        })

    async def broadcast_json(self, data: dict):
        disconnected = []

        for client in list(self.clients):
            try:
                await client.send_json(data)
            except Exception:
                disconnected.append(client)

        for client in disconnected:
            self.clients.pop(client, None)

        if disconnected and data.get("type") != "players":
            await self.broadcast_players()


manager = ConnectionManager()
