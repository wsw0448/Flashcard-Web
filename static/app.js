console.log("app.js loaded");

// ====================================
// HELPERS
// ====================================

/** The reason an API request failed: FastAPI's "detail", or the status code. */
async function problem(response) {
  const data = await response.json().catch(() => null);

  if (typeof data?.detail === "string") {
    return data.detail;
  }

  return `${response.status} ${response.statusText}`;
}


// ====================================
// DYNAMIC DELETE CARD
// ====================================

document.addEventListener("submit", async (event) => {
  const form = event.target.closest("form.delete-card");

  if (!form) {
    return;
  }

  event.preventDefault();

  const cardId = form.dataset.cardId;
  const row = form.closest("tr");
  const status = document.querySelector("#card-status");

  if (!cardId || !row) {
    return;
  }

  const button = form.querySelector("button");
  button.disabled = true;
  status.textContent = "Deleting card...";

  try {
    const response = await fetch(`/api/cards/${cardId}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      throw new Error(await problem(response));
    }

    row.remove();

    const remainingCards = document.querySelectorAll(
      "#cards tbody tr"
    );

    if (remainingCards.length === 0) {
      const message = document.createElement("p");
      message.id = "no-cards";
      message.textContent = "This deck has no cards yet.";

      document.querySelector("#cards").after(message);
    }

    status.textContent = "Card deleted successfully.";
  } catch (error) {
    status.textContent = `Could not delete card: ${error.message}`;
    button.disabled = false;
  }
});
