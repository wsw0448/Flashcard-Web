
<script>
  import { conn, send } from "./socket.svelte.js";

  let { ondone } = $props();
  let selectedDeck = $state("");
  let chatText = $state("");
  let guess = $state("");

  // Show players in descending score order.
  let board = $derived(
    conn.players
      .map((name) => ({
        name,
        score: conn.scores[name] ?? 0,
      }))
      .sort((a, b) => b.score - a.score),
  );

  function pickDeck() {
    if (selectedDeck) {
      send({
        type: "deck",
        deck_id: Number(selectedDeck),
      });
    }
  }

  function sendChat(event) {
    event.preventDefault();

    const text = chatText.trim();

    if (text) {
      send({ type: "chat", text });
      chatText = "";
    }
  }

  function submitAnswer(event) {
    event.preventDefault();

    const text = guess.trim();

    if (!text) return;

    send({ type: "answer", text });
    guess = "";
  }
</script>

<section class="game">
  <h3>Trivia Game</h3>

  <div class="deck">
    <label for="deck">Choose a deck</label>

    <select id="deck" bind:value={selectedDeck}>
      <option value="">Select a deck...</option>

      {#each conn.decks as deck (deck.id)}
        <option value={String(deck.id)}>{deck.title}</option>
      {/each}
    </select>

    <button onclick={pickDeck} disabled={!selectedDeck}>
      Pick Deck
    </button>
  </div>

  {#if conn.question}
    <p class="meta">
      Question {conn.question.number} of {conn.question.total}
      · {conn.question.points} pts
    </p>

    <p class="question">{conn.question.text}</p>

    <form class="answer" onsubmit={submitAnswer}>
      <label for="guess">Your answer:</label>
      <input
        id="guess"
        bind:value={guess}
        autocomplete="off"
      />
      <button type="submit">Answer</button>
    </form>

    {#if conn.result}
      <p class="result" data-result={conn.result}>
        {conn.result === "correct"
          ? "Correct!"
          : "Not quite. Try again."}
      </p>
    {/if}

    <button onclick={() => send({ type: "next" })}>
      Skip question
    </button>
  {:else if conn.deckId !== null && conn.deckId !== ""}
    <p>No active question. Choose a deck to play again.</p>
  {/if}

  <div class="table">
    <div class="chat">
      <h4>Game Chat</h4>

      <ul>
        {#each conn.messages as message, i (i)}
          <li>
            <strong>{message.name}:</strong> {message.text}
          </li>
        {/each}
      </ul>

      <form onsubmit={sendChat}>
        <input
          bind:value={chatText}
          placeholder="Write a message..."
        />
        <button type="submit" disabled={!chatText.trim()}>
          Send
        </button>
      </form>
    </div>

    <ol class="board">
      {#each board as player (player.name)}
        <li>
          <span>{player.name}</span>
          <strong>{player.score}</strong>
        </li>
      {/each}
    </ol>
  </div>

  <button onclick={ondone}>Leave Game</button>
</section>

<style>
  .game {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--space-3);
    max-width: var(--width-study);
    padding: var(--space-5);
    background: var(--color-surface);
    border: 2px solid var(--color-accent);
    border-radius: var(--radius-lg);
  }

  .game h3,
  .game p {
    margin: 0;
  }

  .meta {
    color: var(--color-muted);
  }

  .question {
    font-size: var(--text-card);
    white-space: pre-wrap;
  }

  .answer,
  .deck {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2);
  }

  .table {
    align-self: stretch;
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-3);
  }

  .board {
    flex: 1 1 10rem;
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .board li {
    display: flex;
    justify-content: space-between;
    padding: var(--space-2) var(--space-3);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
  }

  .chat {
    flex: 3 1 16rem;
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    max-height: 16rem;
    min-height: 16rem;
    overflow-y: auto;
    padding: var(--space-3);
    border: 1px solid var(--color-muted);
    border-radius: var(--radius-lg);
  }

  .chat ul {
    margin: 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: var(--space-1, 0.25rem);
  }

  .result[data-result="correct"] {
    color: var(--color-accent);
    font-weight: 600;
  }

  .result[data-result="wrong"] {
    color: var(--color-error);
  }
</style>
