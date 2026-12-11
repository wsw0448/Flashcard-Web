# e2e/test_pages.py
# End-to-end tests: a real browser, driving the real app.

import re

from playwright.sync_api import Page, expect


def test_study_card_flips_and_moves_on(page: Page, make_deck):
    deck = make_deck("Capitals", cards=[("France", "Paris"), ("Japan", "Tokyo")])

    page.goto(f"/decks/{deck['id']}/study")
    page.get_by_role("button", name="France").click()

    expect(page.get_by_role("button", name="Paris")).to_be_visible()
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_text("Card 2 of 2")).to_be_visible()
    expect(page.get_by_role("button", name="Japan")).to_be_visible()


def test_deleting_a_card_needs_no_reload(page: Page, make_deck):
    deck = make_deck("Tidy up", cards=[("Keep me", "1"), ("Delete me", "2")])
    page.goto(f"/decks/{deck['id']}")
    page.evaluate("window.notReloaded = true")

    row = page.get_by_role("row", name=re.compile("Delete me"))
    row.get_by_role("button", name="Delete").click()

    expect(row).to_have_count(0)
    expect(page.get_by_role("row", name=re.compile("Keep me"))).to_be_visible()
    assert page.evaluate("window.notReloaded") is True
