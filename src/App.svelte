<script>
  import Lobby from "./lib/Lobby.svelte";
  import { conn, connect, disconnect } from "./lib/socket.svelte.js";

  let screen = $state("join"); // "join", "lobby" or "game"
  let name = $state("");

  let cleanName = $derived(name.trim());
  let canJoin = $derived(cleanName.length > 0);

  // The server refused us (name taken) or the connection dropped: back to the join form.
  $effect(() => {
    if (conn.error && screen !== "join") {
      screen = "join";
    }
  });

  function join(event) {
    event.preventDefault(); // don't reload the page
    if (canJoin) {
      connect(cleanName);
      screen = "lobby";
    }
  }

  function leave() {
    disconnect();
    screen = "join";
  }
</script>

<main>
  <h2>Trivia Night</h2>

  {#if screen === "join"}
    <form class="join" onsubmit={join}>
      <p>
        <label for="name">Your name</label>
        <input id="name" bind:value={name} maxlength="20" autocomplete="nickname" />
        <span class="hint">{cleanName.length} / 20</span>
        {#if conn.error}
          <span class="error">{conn.error}</span>
        {/if}
      </p>
      <button disabled={!canJoin}>Join</button>
    </form>
  {:else}
    <Lobby you={cleanName} onleave={leave} />
  {/if}
</main>

<style>
  .join {
    max-width: var(--width-study);
  }

  .hint {
    font-size: var(--text-sm);
    color: var(--color-muted);
  }
</style>
