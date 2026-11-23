<script>
  import { conn, send } from "./socket.svelte.js"; // the connection opened in the lobby

  let { ondone } = $props();
  
  function pickDeck(event) {
    send({ type: "deck", deck_id: Number(event.target.value) });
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

  <button onclick={() => send({ type: "next"})]>
    Skip question
  </button>
{/if}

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

  .deck {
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

  .result[data-result="wrong"]{
    color: var(--color-error);
  }
</style>
