// One WebSocket connection shared by every screen.
// It lives in this module (not inside a component) so it stays open
// when App.svelte swaps the Lobby out for the Game.

export const conn = $state({
  status: "idle", // "idle", "connecting", "open" or "closed"
  players: /** @type {string[]} */ ([]),
  messages: /** @type {{ name: string, text: string }[]} */ ([]),
  started: false,
  error: "",
});

/** @type {WebSocket | undefined} */
let ws;

/** @param {string} name */
export function connect(name) {
  disconnect(); // never keep two connections open

  conn.status = "connecting";
  conn.error = "";
  ws = new WebSocket(`ws://localhost:8000/ws?name=${encodeURIComponent(name)}`);

  ws.onopen = () => {
    conn.status = "open";
  };

  ws.onmessage = (event) => {
    const message = JSON.parse(event.data);
    if (message.type === "players") {
      conn.players = message.players;
    } else if (message.type === "chat") {
      conn.messages.push({ name: message.name, text: message.text });
    } else if (message.type === "start") {
      conn.started = true;
    }
  };

  ws.onclose = (event) => {
    conn.status = "closed";
    if (event.code === 4001) {
      conn.error = "Someone in the lobby already has that name.";
    } else if (event.code === 4000) {
      conn.error = "Please enter a name.";
    } else {
      conn.error = "Lost connection to the game server.";
    }
  };
}

/** @param {object} data */
export function send(data) {
  if (ws?.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify(data));
  }
}

export function disconnect() {
  if (ws) {
    ws.onclose = null; // closing on purpose, so don't report an error
    ws.close();
    ws = undefined;
  }
  conn.status = "idle";
  conn.players = [];
  conn.messages = [];
  conn.started = false;
}
