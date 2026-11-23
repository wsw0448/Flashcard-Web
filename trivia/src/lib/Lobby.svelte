<script>
  import { conn, send } from "./socket.svelte.js";

  let { you, onleave } = $props();
</script>

<section class="lobby">
  <h3>Lobby</h3>

  {#if conn.status === "connecting"}
    <p>Connecting to the game server...</p>
  {:else if conn.status === "open"}
    <p>Welcome, {you}!</p>

    <ul class="players">
      {#each conn.players as player (player)}
        <li>{player}</li>
      {/each}
    </ul>
  {:else}
    <p class="error">{conn.error || "Disconnected from server."}</p>
  {/if}

  <div class="lobby-actions">
    <button onclick={onleave}>Leave</button>

    <button
      onclick={() => send({ type: "start" })}
      disabled={conn.status !== "open"}
    >
      Start Game
    </button>
  </div>
</section>

<style>
  .lobby {
    display: flex;
    flex-direction: column;
    gap: var(--space-3);
    max-width: var(--width-study);
  }

  .lobby h3 {
    margin: 0;
  }

  .players {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .players li {
    padding: var(--space-3) var(--space-4);
    background: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: var(--radius);
  }

  .lobby-actions {
    display: flex;
    justify-content: space-between;
  }
</style>
