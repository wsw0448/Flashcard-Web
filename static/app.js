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


// Shuffle an array using Fisher-Yates
function shuffled(items) {
  const result = [...items];

  for (let i = result.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [result[i], result[j]] = [result[j], result[i]];
  }

  return result;
}


/** Holds state. set() changes it and calls every subscriber with the new state. */
function createStore(initial) {
  let state = initial;
  const subscribers = [];

  return {
    get() {
      return state;
    },

    set(changes) {
      state = { ...state, ...changes };

      for (const subscriber of subscribers) {
        subscriber(state);
      }
    },

    subscribe(subscriber) {
      subscribers.push(subscriber);
      subscriber(state);
    },
  };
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


// ====================================
// STUDY PAGE: flashcards, one at a time
// ====================================
const studyPage = document.querySelector("#study");

if (studyPage) {
  const deckId = studyPage.dataset.deckId;
  const studyTitle = document.querySelector("#study-title");
  const studyStatus = document.querySelector("#study-status");
  const studyArea = document.querySelector("#study-area");
  const position = document.querySelector("#study-position");
  const cardButton = document.querySelector("#study-card");
  const prevButton = document.querySelector("#study-prev");
  const nextButton = document.querySelector("#study-next");
  const shuffleButton = document.querySelector("#study-shuffle");
  const progress = document.querySelector("#study-progress");
  const score = document.querySelector("#study-score");
  const gotButton = document.querySelector("#study-got");
  const missedButton = document.querySelector("#study-missed");
  const resultsArea = document.querySelector("#study-results");
  const resultsHeading = document.querySelector("#results-heading");
  const resultsScore = document.querySelector("#results-score");
  const reviewHeading = document.querySelector("#results-review-heading");
  const reviewList = document.querySelector("#results-review");
  const reviewButton = document.querySelector("#study-review");
  const restartButton = document.querySelector("#study-restart");

  // ---------- STATE: everything the page depends on ----------
  const study = createStore({
    status: "loading", // "loading", "error", "empty" or "ready"
    error: "",         // what went wrong, when status is "error"
    title: "",         // the deck's title, once it's loaded
    cards: [],
    current: 0,
    showingBack: false,
    results: {},       // card id -> "got" or "missed", for this round
  });

  // ---------- RENDER: each one draws its part of the page from state ----------
  function renderHeader(state) {
    const title = state.title === "" ? "Study" : `Study: ${state.title}`;
    studyTitle.textContent = title;
    document.title = `${title} · Flashcards`;
    studyStatus.textContent = statusMessage(state);
    studyArea.hidden = state.status !== "ready";
  }

  function statusMessage(state) {
    if (state.status === "loading") {
      return "Loading…";
    }
    if (state.status === "empty") {
      return "This deck has no cards yet.";
    }
    if (state.status === "error") {
      return `Couldn't load this deck: ${state.error}`;
    }
    return "";
  }

  function renderCard(state) {
    if (state.status !== "ready") {
      return; // no card to show
    }
    const card = state.cards[state.current];
    cardButton.textContent = state.showingBack ? card.back : card.front; // text, never HTML
    cardButton.dataset.side = state.showingBack ? "back" : "front";     // for the CSS
    position.textContent = `Card ${state.current + 1} of ${state.cards.length}`;
    prevButton.disabled = state.current === 0;
    nextButton.disabled = state.current === state.cards.length - 1;
    gotButton.disabled = !state.showingBack;    // look at the answer first
    missedButton.disabled = !state.showingBack;
  }

  function renderProgress(state) {
    if (state.status !== "ready") {
      return;
    }
    // 1. Make the dots, only when the number of cards has changed
    if (progress.children.length !== state.cards.length) {
      const items = state.cards.map((card, index) => {
        const dot = document.createElement("button");
        dot.type = "button";
        dot.addEventListener("click", () => goTo(index));

        const item = document.createElement("li");
        item.append(dot);
        return item;
      });
      progress.replaceChildren(...items);
    }

    // 2. Update the dots that are already there
    const dots = progress.querySelectorAll("button");
    dots.forEach((dot, index) => {
      const result = state.results[state.cards[index].id]; // "got", "missed" or undefined
      dot.dataset.state = index < state.current ? "past" : "ahead";
      dot.dataset.result = result ?? "none";
      const label = result ? `Card ${index + 1}, ${result}` : `Card ${index + 1}`;
      dot.setAttribute("aria-label", label);
      if (index === state.current) {
        dot.setAttribute("aria-current", "step");
      } else {
        dot.removeAttribute("aria-current");
      }
    });
  }

  study.subscribe(renderHeader);
  study.subscribe(renderCard);
  study.subscribe(renderProgress);

  // ---------- EVENTS: change state, and the subscribers do the rest ----------
  function goTo(index) {
    study.set({ current: index, showingBack: false }); // a new card starts on its front
  }

  function grade(result) {
    const state = study.get();
    const card = state.cards[state.current];
    const isLast = state.current === state.cards.length - 1;

    study.set({
      results: { ...state.results, [card.id]: result },
      current: isLast ? state.current : state.current + 1,
      showingBack: false,
    });
  }

  cardButton.addEventListener("click", () => {
    study.set({ showingBack: !study.get().showingBack });
  });
  prevButton.addEventListener("click", () => goTo(study.get().current - 1));
  nextButton.addEventListener("click", () => goTo(study.get().current + 1));
  shuffleButton.addEventListener("click", () => {
    study.set({ cards: shuffled(study.get().cards), current: 0, showingBack: false });
  });
  gotButton.addEventListener("click", () => grade("got"));
  missedButton.addEventListener("click", () => grade("missed"));

  async function loadStudy() {
    try {
      const [deckResponse, cardsResponse] = await Promise.all([
        fetch(`/api/decks/${deckId}`),
        fetch(`/api/decks/${deckId}/cards`),
      ]);
      if (!deckResponse.ok) {
        throw new Error(await problem(deckResponse));
      }
      if (!cardsResponse.ok) {
        throw new Error(await problem(cardsResponse));
      }
      const deck = await deckResponse.json();
      const cards = await cardsResponse.json();
      study.set({
        title: deck.title,
        cards,
        status: cards.length === 0 ? "empty" : "ready",
      });
    } catch (error) {
      study.set({ status: "error", error: error.message });
    }
  }

  loadStudy();
}
