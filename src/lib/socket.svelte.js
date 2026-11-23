// One WebSocket connection shared by every screen.
// It lives in this module (not inside a component) so it stays open
// when App.svelte swaps the Lobby out for the Game.

export const conn = $state({
  status: "idle",
  players: /** @type {string[]} */ ([]),
  messages: /** @type {{ name: string, text: string }[]} */ ([]),
  started: false,
  error: "",
  // the game
  decks: /** @type {{ id: number, title: string }[]} */ ([]),
  deckId: /** @type {number | ""} */ (""),
  question: /** @type {{ number: number, total: number, text: string, points: number } | null} */ (null),
  scores: /** @type {Record<string, number>} */ ({}),
  result: "", // "", "correct" or "wrong"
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
    } else if (message.type === "decks") {
      conn.decks = message.decks;
    } else if (message.type === "deck") {
      conn.deckId = message.deck_id;
    } else if (message.type === "question") {
      conn.question = message.question;
      conn.result = "";
    } else if (message.type === "scores") {
      conn.scores = message.scores;
    } else if (message.type === "result") {
      conn.result = message.correct ? "correct" : "wrong";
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

  conn.decks = [];
  conn.deckId = "";
  conn.question = null;

  conn.scores = {};
  conn.result = "";
}

