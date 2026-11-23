export const conn = $state({
  status: "idle",
  players: [],
  messages: [],
  started: false,
  error: "",

  decks: [],
  deckId: null,
  question: null,
  scores: {},
  result: "",

  roundOver: false,
  finalRankings: [],
  correctAnswer: null,

});

let socket = null;

export function connect(name) {
  if (socket) {
    socket.close();
  }

  conn.status = "connecting";
  conn.error = "";
  conn.players = [];
  conn.messages = [];
  conn.started = false;
  conn.decks = [];
  conn.deckId = null;
  conn.question = null;
  conn.scores = {};
  conn.result = "";
  conn.correctAnswer = null;

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";

  socket = new WebSocket(
    `${protocol}//${window.location.host}/ws?name=${encodeURIComponent(name)}`
  );

  socket.onopen = () => {
    conn.status = "open";
  };

  socket.onmessage = (event) => {
    const message = JSON.parse(event.data);

    if (message.type === "players") {
      conn.players = message.players;
    } else if (message.type === "start") {
      conn.started = true;
    } else if (message.type === "decks") {
      conn.decks = message.decks;
    } else if (message.type === "deck") {
      conn.deckId = message.deck_id;
    } else if (message.type === "question") {
      conn.question = message.question;
      conn.result = "";
      conn.correctAnswer = null;
    } else if (message.type === "scores") {
      conn.scores = message.scores;
    } else if (message.type === "round_over") {
      conn.finalRankings = message.rankings;
      conn.roundOver = true;
    } else if (message.type === "answer_correct") {
      conn.correctAnswer = {
        name: message.name,
        answer: message.answer,
        points: message.points,
      };
    } else if (message.type === "result") {
        conn.result = message.correct ? "correct" : "wrong";
    } else if (message.type === "chat") {
      conn.messages = [...conn.messages, message];
    }
  };

  socket.onerror = () => {
    conn.error = "Could not connect to the game server.";
  };

  socket.onclose = (event) => {
    conn.status = "closed";

    if (event.code === 4001) {
      conn.error = "Someone in the lobby already has that name.";
    } else if (event.code === 4000) {
      conn.error = "A name is required.";
    }
  };
}

export function send(message) {
  if (socket && socket.readyState === WebSocket.OPEN) {
    socket.send(JSON.stringify(message));
  }
}

export function disconnect() {
  if (socket) {
    const oldSocket = socket;
    socket = null;
    oldSocket.close();
  }

  conn.status = "idle";
  conn.players = [];
  conn.messages = [];
  conn.started = false;
  conn.error = "";
  conn.decks = [];
  conn.deckId = null;
  conn.question = null;
  conn.scores = {};
  conn.result = "";

  conn.roundOver = false;
  conn.finalRankings = [];
  conn.correctAnswer = null;
}
