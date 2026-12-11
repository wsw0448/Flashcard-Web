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
    image: document.querySelector("#study-image"),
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

    const showPicture = card.image_url !== null && !state.showingBack;

    el.image.hidden = !showPicture;

    if (showPicture) {
      el.image.src = card.image_url;
      el.image.alt = card.image_alt;
    }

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


// ====================================
// DECKS PAGE: one page at a time, from the API
// ====================================
const deckBrowser = document.querySelector("#deck-browser");

if (deckBrowser) {
  const deckStatus = document.querySelector("#deck-status");
  const deckList = document.querySelector("#deck-list");
  const pagerInfo = document.querySelector("#pager-info");
  const pager = document.querySelector("#pager");
  const myId = Number(deckBrowser.dataset.userId); // 0 when logged out

  // ---------- STATE: one page of decks, and where it sits in the whole list ----------
  const decks = createStore({
    status: "loading", // "loading", "error", "empty" or "ready"
    error: "",
    items: [],         // the decks on this page
    page: 1,
    size: 0,
    pages: 1,
    total: 0,
  });

  // ---------- RENDER ----------
  function renderStatus(state) {
    if (state.status === "loading") {
      deckStatus.textContent = "Loading decks…";
    } else if (state.status === "empty") {
      deckStatus.textContent = "No decks yet.";
    } else if (state.status === "error") {
      deckStatus.textContent = `Couldn't load the decks: ${state.error}`;
    } else {
      deckStatus.textContent = "";
    }
  }

  function renderDecks(state) {
    const cards = state.items.map((deck) => {
      const link = document.createElement("a");
      link.href = `/decks/${deck.id}`;
      link.textContent = deck.title; // text, never HTML

      const visibility = document.createElement("small");
      visibility.textContent = deck.is_public ? "Public" : "Private";

      const item = document.createElement("li");
      item.append(link, visibility);

      if (deck.description) {
        const description = document.createElement("p");
        description.textContent = deck.description;
        item.append(description);
      }
      if (deck.user_id === myId) {
        item.append(ownerActions(deck));
      }
      return item;
    });
    deckList.replaceChildren(...cards);
  }

  /** Edit and Delete, for a deck you own. */
  function ownerActions(deck) {
    const edit = document.createElement("a");
    edit.href = `/decks/${deck.id}/edit`;
    edit.className = "button-link";
    edit.textContent = "Edit";

    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Delete";
    remove.addEventListener("click", () => deleteDeck(deck, remove));

    const actions = document.createElement("div");
    actions.className = "deck-actions";
    actions.append(edit, remove);
    return actions;
  }

  async function deleteDeck(deck, button) {
    if (!confirm(`Delete "${deck.title}"? This can't be undone.`)) {
      return; // they clicked Cancel
    }
    button.disabled = true; // no second click while we wait
    try {
      const response = await fetch(`/api/decks/${deck.id}`, { method: "DELETE" });
      if (!response.ok) {
        throw new Error(await problem(response));
      }
      loadPage(decks.get().page); // the same page again, one deck shorter
    } catch (error) {
      deckStatus.textContent = `Couldn't delete that deck: ${error.message}`;
      button.disabled = false;
    }
  }

  function pageLink(page, text, isCurrent = false) {
    const link = document.createElement("a");
    link.href = `/decks?page=${page}`;
    link.textContent = text;
    link.dataset.page = page;
    if (isCurrent) {
      link.setAttribute("aria-current", "page");
    }
    return link;
  }

  function renderPager(state) {
    if (state.items.length === 0) {
      pagerInfo.textContent = "";
    } else {
      const first = (state.page - 1) * state.size + 1;
      const last = first + state.items.length - 1;
      pagerInfo.textContent = `Showing ${first}–${last} of ${state.total} decks`;
    }

    const links = [];
    if (state.pages > 1) {
      if (state.page > 1) {
        links.push(pageLink(state.page - 1, "‹ Prev"));
      }
      for (let p = 1; p <= state.pages; p += 1) {
        links.push(pageLink(p, String(p), p === state.page));
      }
      if (state.page < state.pages) {
        links.push(pageLink(state.page + 1, "Next ›"));
      }
    }
    pager.replaceChildren(...links);
  }

  decks.subscribe(renderStatus);
  decks.subscribe(renderDecks);
  decks.subscribe(renderPager);

  // ---------- LOAD: ask the API for one page ----------
  /** The page number in the address bar: /decks?page=3 gives 3, anything odd gives 1. */
  function pageFromUrl() {
    const page = Number(new URLSearchParams(location.search).get("page"));
    return Number.isInteger(page) && page >= 1 ? page : 1;
  }

  async function loadPage(page) {
    decks.set({ status: "loading" });
    try {
      const response = await fetch(`/api/decks?page=${page}`);
      if (!response.ok) {
        throw new Error(await problem(response));
      }
      const data = await response.json();
      if (data.page !== page) {
        history.replaceState(null, "", `/decks?page=${data.page}`); // ?page=99 → ?page=6
      }
      decks.set({ ...data, status: data.total === 0 ? "empty" : "ready" });
    } catch (error) {
      decks.set({ status: "error", error: error.message });
    }
  }

  // ---------- EVENTS: a pager click asks for JSON, not a whole new page ----------
  pager.addEventListener("click", (event) => {
    const link = event.target.closest("a");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey) {
      return; // Ctrl/Cmd/Shift-click: let the browser open a new tab as usual
    }
    event.preventDefault();
    const page = Number(link.dataset.page);
    history.pushState(null, "", `/decks?page=${page}`);
    loadPage(page);
  });

  window.addEventListener("popstate", () => loadPage(pageFromUrl())); // Back and Forward

  loadPage(pageFromUrl());
}
