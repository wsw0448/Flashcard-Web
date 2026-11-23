<script>
  import { conn, send } from "./socket.svelte.js"; // the connection opened in the lobby

  let { ondone } = $props();

  let message = $state(""); // the chat box

  // Everyone in the game with their points, highest first.
  let board = $derived(
    conn.players
      .map((name) => ({ name, score: conn.scores[name] ?? 0 }))
      .sort((a, b) => b.score - a.score),
  );

  function pickDeck(event) {
    send({ type: "deck", deck_id: Number(event.target.value) });
  }

  function sendMessage(event) {
    event.preventDefault(); // don't reload the page
    const text = message.trim();
    if (!text) return;
    send({ type: "chat", text });
    message = "";
  }

  let guess = $state(""); // enter answer

  function submitAnswer(event) {
    event.preventDefault();

    const text = guess.trim();
    if (!text) return;

    send({ type: "answer", text });
    guess = "";
  }

</script>

<section class="game">
  <p class="deck">
    <label for="deck">Deck</label>
    <select id="deck" value={conn.deckId} onchange={pickDeck}>
      <option value="" disabled>Choose a deck…</option>
      {#each conn.decks as deck (deck.id)}
        <option value={deck.id}>{deck.title}</option>
      {/each}
    </select>
  </p>

  {#if conn.question}
    <p class="meta">
      Question {conn.question.number} of {conn.question.total} · {conn.question.points} pts
    </p>
    <p class="question">{conn.question.text}</p>

    
    <form class="answer" onsubmit={submitAnswer}>
      <label for="guess">Your answer:</label>
      <input id="guess" bind:value={guess} autocomplete="off" />
      <button>Answer</button>
    </form>

    {#if conn.result}
      <p class="result" data-result={conn.result}>
        {conn.result === "correct" ? "Correct!" : "Not quite. Try again."}
      </p>
    {/if}
  

    <button onclick={() => send({ type: "next" })}>Skip question</button>
  {/if}
  
  <div class="table">
    <div class="chat">
      {#if conn.messages.length === 0}
        <p class="meta">No messages yet.</p>
      {:else}
        <ul>
          {#each conn.messages as m, i (i)}
            <li><strong>{m.name}:</strong> {m.text}</li>
          {/each}
        </ul>
      {/if}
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

  <form class="answer" onsubmit={sendMessage}>
    <label for="message">Send a message:</label>
    <input id="message" bind:value={message} autocomplete="off" />
    <button>Send</button>
  </form>

  <button onclick={ondone}>Leave game</button>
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

.answer button {
  display: inline-block;
  visibility: visible;
  opacity: 1;
  min-width: 80px;
  min-height: 36px;
  background: purple;
  color: white;
  border: 1px solid black;
  padding: 8px 16px;
}

</style>
