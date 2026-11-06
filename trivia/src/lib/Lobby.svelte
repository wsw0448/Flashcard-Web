<script>
  import { WAITING } from "./mock.js";

  let { you, onleave } = $props();

  // the players already waiting, then you
  let players = $derived([...WAITING, { id: "you", name: you }]);
</script>

<section class="lobby">
  <h3>Lobby</h3>
  <ul class="players">
    {#each players as player (player.id)}
      <li>{player.name}</li>
    {/each}
  </ul>
  <button type="button" onclick={onleave}>Leave</button>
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

  .lobby button {
    align-self: flex-start;
  }
</style>
