<script>
  import Lobby from "./lib/Lobby.svelte";
  import { WAITING } from "./lib/mock.js";

  let screen = $state("join"); // "join" or "lobby"
  let name = $state("");

  let cleanName = $derived(name.trim());
  let nameError = $derived.by(() => {
    const taken = WAITING.some(
      (player) => player.name.toLowerCase() === cleanName.toLowerCase()
    );
    return taken ? "Someone in the lobby already has that name." : "";
  });
  let canJoin = $derived(cleanName.length > 0 && nameError === "");

  function join(event) {
    event.preventDefault(); // don't reload the page
    if (canJoin) {
      screen = "lobby";
    }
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
        {#if nameError}
          <span class="error">{nameError}</span>
        {/if}
      </p>
      <button disabled={!canJoin}>Join</button>
    </form>
  {:else}
    <Lobby you={cleanName} onleave={() => (screen = "join")} />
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
