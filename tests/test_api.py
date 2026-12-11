from models import Deck



def test_owner_sees_their_private_deck(client, make_user, make_deck, log_in):

    # ARRANGE
    ada = make_user("ada")
    deck = make_deck(ada, "Ada's secrets", is_public=False)
    log_in(ada)

    # ACT
    response = client.get(f"/api/decks/{deck.id}")

    # ASSERT
    assert response.status_code == 200
    assert response.json()["title"] == "Ada's secrets"


def test_stranger_gets_404_for_a_private_deck(client, make_user, make_deck, log_in):

    ada = make_user("ada")
    grace = make_user("grace")

    deck = make_deck(ada, "Ada's secrets", is_public=False)

    log_in(grace)

    response = client.get(f"/api/decks/{deck.id}")

    assert response.status_code == 404


def test_form_post_without_same_origin_header_is_refused(
    client, session, make_user, make_deck, log_in
):
    # ARRANGE
    ada = make_user("ada")
    deck = make_deck(ada, "Keep me")
    log_in(ada)

    # ACT
    response = client.post(f"/users/{ada.id}/delete", data={})

    # ASSERT
    assert response.status_code == 403
    assert session.get(Deck, deck.id) is not None


def test_first_page_has_six_decks(client, make_user, make_deck):

    # ARRANGE
    ada = make_user("ada")

    for n in range(8):
        make_deck(ada, f"Deck {n}")

    # ACT
    body = client.get("/api/decks").json()

    # ASSERT
    assert len(body["items"]) == 6
    assert body["total"] == 8
    assert body["pages"] == 2
