<script>
  import { conn, send } from "./socket.svelte.js";

  let { ondone } = $props();
  let selectedDeck = $state("");
  let chatText = $state("");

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

  {#if conn.deckId !== null}
    {#if conn.question}
      <p class="meta">
        Question {conn.question.number} of {conn.question.total}
        · {conn.question.points} pts
      </p>

      <p class="question">{conn.question.text}</p>

      <button onclick={() => send({ type: "next" })}>
        Skip question
      </button>
    {:else}
      <p>No active question. Choose a deck to play again.</p>
    {/if}
  {/if}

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
      <input bind:value={chatText} placeholder="Write a message..." />
      <button type="submit" disabled={!chatText.trim()}>Send</button>
    </form>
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

.answer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

.chat {
  align-self: stretch;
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
