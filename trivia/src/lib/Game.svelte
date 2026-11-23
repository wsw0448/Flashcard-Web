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

  
  function playAgain() {
    conn.roundOver = false;
    conn.finalRankings = [];
    conn.question = null;
    conn.deckId = null;
    conn.scores = {};
  }

</script>

<section class="game">
  {#if conn.correctAnswer}
    <div class="answer-announcement">
      <h2>{conn.correctAnswer.name} Correct!</h2>

      <p class="announcement-answer">
        {conn.correctAnswer.answer}
      </p>

      <p>
        +{conn.correctAnswer.points} points
      </p>

      <p class="announcement-wait">
        Preparing the next question...
      </p>
    </div>

  {:else if conn.roundOver}
    <div class="results">
      <h2>Game Results</h2>
      <p>Congratulations to all players!</p>

      <div class="podium">
        {#if conn.finalRankings[1]}
          <div class="podium-place silver">
            <span class="medal">🥈</span>
            <strong>2nd Place</strong>
            <span>{conn.finalRankings[1].name}</span>
            <strong>{conn.finalRankings[1].score} pts</strong>
          </div>
        {/if}

        {#if conn.finalRankings[0]}
          <div class="podium-place gold">
            <span class="medal">🥇</span>
            <strong>1st Place</strong>
            <span>{conn.finalRankings[0].name}</span>
            <strong>{conn.finalRankings[0].score} pts</strong>
          </div>
        {/if}

        {#if conn.finalRankings[2]}
          <div class="podium-place bronze">
            <span class="medal">🥉</span>
            <strong>3rd Place</strong>
            <span>{conn.finalRankings[2].name}</span>
            <strong>{conn.finalRankings[2].score} pts</strong>
          </div>
        {/if}
      </div>

      {#if conn.finalRankings.length > 3}
        <h3>Other Players</h3>
        <ol class="other-rankings" start="4">
          {#each conn.finalRankings.slice(3) as player}
            <li>
              <span>{player.name}</span>
              <strong>{player.score} pts</strong>
            </li>
          {/each}
        </ol>
      {/if}

      <button onclick={playAgain}>Play Again</button>
      <button onclick={ondone}>Leave Game</button>
    </div>
  {:else}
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


  /* after game finished */
  .results {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: var(--space-3);
    text-align: center;
  }

  .podium {
    width: 100%;
    display: flex;
    align-items: flex-end;
    justify-content: center;
    gap: var(--space-3);
    margin: var(--space-4) 0;
  }

  .podium-place {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-2);
    padding: var(--space-3);
    border: 2px solid var(--color-border);
    border-radius: var(--radius-lg);
    overflow-wrap: anywhere;
    text-align: center;
  }

  .podium-place.gold {
    min-height: 14rem;
    border-color: #d4a017;
    background: #fff4cc;
    color: #765300;
  }

  .podium-place.silver {
    min-height: 12rem;
    border-color: #aab4c0;
    background: #edf0f4;
    color: #46515e;
  }

  .podium-place.bronze {
    min-height: 10rem;
    border-color: #b87333;
    background: #f8e3d2;
    color: #75401e;
  }

  .medal {
    font-size: 2.5rem;
  }

  .other-rankings {
    width: 100%;
    max-width: 24rem;
    text-align: left;
  }

  .other-rankings li {
    display: flex;
    justify-content: space-between;
    gap: var(--space-3);
    padding: var(--space-2);
    border-bottom: 1px solid var(--color-border);
  }

  .podium-place.gold {
    order: 1;
    height: 12rem;
    min-height: 12rem;
  }

  .podium-place.silver {
    order: 2;
    height: 9rem;
    min-height: 9rem;
  }

  .podium-place.bronze {
    order: 3;
    height: 7rem;
    min-height: 7rem;
  }


  .answer-announcement {
    width: 100%;
    min-height: 20rem;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-3);
    text-align: center;
  }

  .announcement-icon {
    font-size: 4rem;
  }

  .answer-announcement h2 {
    font-size: 2rem;
    color: var(--color-accent);
  }

  .announcement-answer {
    font-size: 1.5rem;
    font-weight: 700;
  }

  .announcement-wait {
    color: var(--color-muted);
    font-size: 0.9rem;
  }
</style>
