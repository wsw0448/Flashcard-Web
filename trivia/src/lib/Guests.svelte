import GuestList from "./GuestList.svelte";

<script>
  let guests = $state([]);
  let draft = $state("");
  let nextId = 1; // not $state: nothing on the page shows it

  function add(event) {
    event.preventDefault(); // don't reload the page
    const name = draft.trim();
    if (name === "") {
      return;
    }
    guests.push({ id: nextId, name });
    nextId += 1;
    draft = "";
  }

  function remove(id) {
    guests = guests.filter((guest) => guest.id !== id);
  }
</script>

<form onsubmit={add}>
  <p>
    <label for="guest">Guest</label>
    <input id="guest" bind:value={draft} />
  </p>
  <button>Add</button>
</form>

<GuestList {guests} onremove={remove} />
