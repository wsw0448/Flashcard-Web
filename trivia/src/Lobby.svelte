<script>
  import { conn, send } from "./socket.svelte.js";

  let { you, onleave } = $props();
</script>

<section class="lobby">
  <h3>Lobby</h3>

  {#if conn.status === "connecting"}
    <p>Connecting to the game server...</p>
  {:else}
    <ul class="players">
      {#each conn.players as player (player)}
        <li>{player}</li>
      {/each}
    </ul>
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
