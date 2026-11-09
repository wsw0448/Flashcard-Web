# /realtime/ws_manager.py
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # each open connection -> the player name it joined with
        self.clients: dict[WebSocket, str] = {}

    def player_names(self) -> list[str]:
        return list(self.clients.values())

    async def connect(self, ws: WebSocket, name: str) -> bool:
        """Accept the connection. Returns False (and closes it) if the name is taken."""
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
        await self.broadcast_json({"type": "players", "players": self.player_names()})

    async def broadcast_json(self, data: dict):
        for client in list(self.clients):
            try:
                await client.send_json(data)
            except Exception:
                self.clients.pop(client, None)  # it's gone; drop it quietly


manager = ConnectionManager()
