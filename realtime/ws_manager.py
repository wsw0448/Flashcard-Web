# /realtime/ws_manager.py
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # each open connection -> the player name it joined with
        self.clients: dict[WebSocket, str] = {}

        # the game everyone is playing
        self.questions: list[dict] = []  # this round's cards, shuffled
        self.current = 0  # index of the question being asked
        self.scores: dict[str, int] = {}  # player name -> points

    def player_names(self) -> list[str]:
        return list(self.clients.values())

    def current_question(self) -> dict | None:
        """The question being asked, or None between rounds."""
        if self.current < len(self.questions):
            return self.questions[self.current]
        return None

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
        if not self.clients:
            # the last player left: clear the game for whoever joins next
            self.questions = []
            self.current = 0
            self.scores = {}

    async def broadcast_players(self):
        await self.broadcast_json({"type": "players", "players": self.player_names()})

    async def broadcast_json(self, data: dict):
        for client in list(self.clients):
            await self.send_json(client, data)

    async def send_json(self, client: WebSocket, data: dict):
        """Send to one player."""
        try:
            await client.send_json(data)
        except Exception:
            self.clients.pop(client, None)  # it's gone; drop it quietly

    async def say(self, text: str):
        """Post a chat message from the game itself."""
        await self.broadcast_json({"type": "chat", "name": "Host", "text": text})


manager = ConnectionManager()
