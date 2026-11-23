console.log("app.js loaded");

async function problem(response) {
  const data = await response.json().catch(() => null);

  if (typeof data?.detail === "string") {
    return data.detail;
  }

  return `${response.status} ${response.statusText}`;
}

function shuffled(items) {
  const result = [...items];

  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }

  return result;
}

// Delete cards on the deck detail page.
document.addEventListener("submit", async (event) => {
  const form = event.target.closest("form.delete-card");

  if (!form) return;

  event.preventDefault();

  const cardId = form.dataset.cardId;
  const row = form.closest("tr");
  const status = document.querySelector("#card-status");
  const button = form.querySelector("button");

  if (!cardId || !row || !button) return;

  button.disabled = true;

  if (status) {
    status.textContent = "Deleting card...";
  }

  try {
    const response = await fetch(`/api/cards/${cardId}`, {
      method: "DELETE",
      credentials: "same-origin",
    });

    if (!response.ok) {
      throw new Error(await problem(response));
    }

    row.remove();

    const table = document.querySelector("#cards");
    const remaining = table?.querySelectorAll("tbody tr").length ?? 0;

    if (remaining === 0 && table) {
      const message = document.createElement("p");
      message.id = "no-cards";
      message.textContent = "This deck has no cards yet.";

      table.after(message);
    }

    if (status) {
      status.textContent = "Card deleted successfully.";
    }
  } catch (error) {
    if (status) {
      status.textContent = `Could not delete card: ${error.message}`;
    }

    button.disabled = false;
  }
});

// Study page
const studyPage = document.querySelector("#study");

if (studyPage) {
  const deckId = studyPage.dataset.deckId;

  const el = {
    title: document.querySelector("#study-title"),
    status: document.querySelector("#study-status"),
    area: document.querySelector("#study-area"),
    position: document.querySelector("#study-position"),
    card: document.querySelector("#study-card"),
    prev: document.querySelector("#study-prev"),
    next: document.querySelector("#study-next"),
    shuffle: document.querySelector("#study-shuffle"),
    progress: document.querySelector("#study-progress"),
    score: document.querySelector("#study-score"),
    got: document.querySelector("#study-got"),
    missed: document.querySelector("#study-missed"),
    results: document.querySelector("#study-results"),
    resultsHeading: document.querySelector("#results-heading"),
    resultsScore: document.querySelector("#results-score"),
    reviewHeading: document.querySelector("#results-review-heading"),
    reviewList: document.querySelector("#results-review"),
    review: document.querySelector("#study-review"),
    restart: document.querySelector("#study-restart"),
  };

  const state = {
    status: "loading",
    error: "",
    title: "",
    cards: [],
    originalCards: [],
    current: 0,
    showingBack: false,
    results: {},
    reviewMode: false,
  };

  function setStatus(status, error = "") {
    state.status = status;
    state.error = error;
    render();
  }

  function render() {
    const ready = state.status === "ready";
    const card = state.cards[state.current];

    el.title.textContent = state.title
      ? `Study: ${state.title}`
      : "Study";

    document.title = `${el.title.textContent} · Flashcards`;

    el.status.textContent =
      state.status === "loading" ? "Loading..." :
      state.status === "error" ? `Couldn't load this deck: ${state.error}` :
      state.status === "empty" ? "This deck has no cards yet." : "";

    el.area.hidden = !ready;
    el.results.hidden = state.status !== "complete";

    if (!ready || !card) return;

    const known = Object.values(state.results)
      .filter(result => result === "got").length;

    const missed = Object.values(state.results)
      .filter(result => result === "missed").length;

    el.score.textContent = `Known: ${known} · Missed: ${missed}`;

    el.card.textContent = state.showingBack
      ? card.back
      : card.front;

    el.card.dataset.side = state.showingBack ? "back" : "front";

    el.position.textContent =
      `Card ${state.current + 1} of ${state.cards.length}`;

    el.prev.disabled = state.current === 0;
    el.next.disabled = state.current === state.cards.length - 1;

    el.got.disabled = !state.showingBack;
    el.missed.disabled = !state.showingBack;

    renderProgress();
  }

  function renderProgress() {
    const cards = state.cards;

    if (el.progress.children.length !== cards.length) {
      el.progress.replaceChildren();

      cards.forEach((card, index) => {
        const item = document.createElement("li");
        const button = document.createElement("button");

        button.type = "button";
        button.addEventListener("click", () => goTo(index));

        item.append(button);
        el.progress.append(item);
      });
    }

    el.progress.querySelectorAll("button").forEach((button, index) => {
      const card = cards[index];
      const result = state.results[card.id];

      button.dataset.state = index < state.current ? "past" : "ahead";
      button.dataset.result = result ?? "none";

      button.setAttribute(
        "aria-label",
        result
          ? `Card ${index + 1}, ${result}`
          : `Card ${index + 1}`
      );

      if (index === state.current) {
        button.setAttribute("aria-current", "step");
      } else {
        button.removeAttribute("aria-current");
      }
    });
  }

  function goTo(index) {
    if (index < 0 || index >= state.cards.length) return;

    state.current = index;
    state.showingBack = false;

    render();
  }

  function finishRound() {
    const known = Object.values(state.results)
      .filter(result => result === "got").length;

    const missed = Object.values(state.results)
      .filter(result => result === "missed").length;

    const missedCards = state.cards.filter(
      card => state.results[card.id] === "missed"
    );

    state.status = "complete";
    render();

    el.resultsScore.textContent =
      `You knew ${known} and missed ${missed} out of ${state.cards.length} cards.`;

    el.reviewList.replaceChildren();

    missedCards.forEach(card => {
      const item = document.createElement("li");
      item.textContent = `${card.front} — ${card.back}`;
      el.reviewList.append(item);
    });

    el.reviewHeading.hidden = missedCards.length === 0;
    el.reviewList.hidden = missedCards.length === 0;
    el.review.disabled = missedCards.length === 0;

    el.resultsHeading.focus();
  }

  function grade(result) {
    const card = state.cards[state.current];

    if (!card) return;

    state.results[card.id] = result;

    // Find the next card that has not been graded.
    const nextIndex = state.cards.findIndex(
      (candidate, index) =>
        index > state.current && !state.results[candidate.id]
    );

    if (nextIndex !== -1) {
      goTo(nextIndex);
      return;
    }

    // Check whether any card remains ungraded.
    const ungradedIndex = state.cards.findIndex(
      candidate => !state.results[candidate.id]
    );

    if (ungradedIndex !== -1) {
      goTo(ungradedIndex);
      return;
    }

    finishRound();
  }

  function startCards(cards, reviewMode = false) {
    state.cards = [...cards];
    state.results = {};
    state.current = 0;
    state.showingBack = false;
    state.reviewMode = reviewMode;

    if (cards.length === 0) {
      setStatus("empty");
      return;
    }

    setStatus("ready");
  }

  // Flip the card.
  el.card.addEventListener("click", () => {
    if (state.status !== "ready") return;

    state.showingBack = !state.showingBack;
    render();
  });

  // Navigation.
  el.prev.addEventListener("click", () => {
    goTo(state.current - 1);
  });

  el.next.addEventListener("click", () => {
    goTo(state.current + 1);
  });

  // Shuffle cards.
  el.shuffle.addEventListener("click", () => {
    state.cards = shuffled(state.cards);
    state.current = 0;
    state.showingBack = false;

    render();
  });

  // Grade cards.
  el.got.addEventListener("click", () => grade("got"));
  el.missed.addEventListener("click", () => grade("missed"));

  // Review missed cards.
  el.review.addEventListener("click", () => {
    const missedCards = state.cards.filter(
      card => state.results[card.id] === "missed"
    );

    startCards(missedCards, true);
  });

  // Restart the original deck.
  el.restart.addEventListener("click", () => {
    startCards(shuffled(state.originalCards), false);
  });

  async function loadStudy() {
    if (!deckId) {
      setStatus("error", "Missing deck ID in the study page.");
      return;
    }

    try {
      const [deckResponse, cardsResponse] = await Promise.all([
        fetch(`/api/decks/${deckId}`, {
          credentials: "same-origin",
        }),
        fetch(`/api/decks/${deckId}/cards`, {
          credentials: "same-origin",
        }),
      ]);

      if (!deckResponse.ok) {
        throw new Error(await problem(deckResponse));
      }

      if (!cardsResponse.ok) {
        throw new Error(await problem(cardsResponse));
      }

      const deck = await deckResponse.json();
      const cards = await cardsResponse.json();

      if (!Array.isArray(cards)) {
        throw new Error("Invalid card data received from the server.");
      }

      state.title = deck.title;
      state.originalCards = [...cards];

      startCards(cards);
    } catch (error) {
      setStatus("error", error.message);
    }
  }

  loadStudy();
}
