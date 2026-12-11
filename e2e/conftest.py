# e2e/conftest.py
# Fixtures for the browser tests. `page` comes from pytest-playwright.

import re
import uuid

import pytest
from playwright.sync_api import Page, expect

PASSWORD = "password123"


@pytest.fixture
def user(page: Page):
    """A brand-new user, registered and logged in through the real pages."""

    name = "e2e" + uuid.uuid4().hex[:8]
    email = f"{name}@example.com"

    page.goto("/register")
    page.get_by_label("Username").fill(name)
    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()

    expect(page).to_have_url(re.compile("/login"))

    page.get_by_label("Email").fill(email)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()

    expect(page.get_by_text(f"Logged in as {name}")).to_be_visible()

    return name


@pytest.fixture
def make_deck(page: Page, user):
    """make_deck("Title", cards=[("front", "back"), …]) adds a deck through the API."""

    def _make_deck(title, cards=(), is_public=True):
        response = page.request.post(
            "/api/decks",
            data={"title": title, "is_public": is_public},
        )
        assert response.ok, response.text()

        deck = response.json()

        for front, back in cards:
            added = page.request.post(
                f"/api/decks/{deck['id']}/cards",
                data={"front": front, "back": back},
            )
            assert added.ok, added.text()

        return deck

    return _make_deck
