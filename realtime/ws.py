from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from realtime.ws_manager import manager
from realtime.trivia import load_deck, public_decks

import random

router = APIRouter()


async def send_question():
    """Tell everyone the question being asked, or that the round is over."""
    q = manager.current_question()

    if q is None:
        await manager.broadcast_json({
            "type": "question",
            "question": None,
        })
        return

    await manager.broadcast_json({
        "type": "question",
        "question": {
            "number": manager.current + 1,
            "total": len(manager.questions),
            "text": q["text"],
            "points": q["points"],
        },
    })


async def pick_deck(name: str, deck_id):
    if not isinstance(deck_id, int):
        return

    found = load_deck(deck_id)

    if found is None:
        return

    title, questions = found

    if not questions:
        await manager.say(
            f"{title} has no cards yet. Pick another deck."
        )
        return

    random.shuffle(questions)
    manager.questions = questions
    manager.current = 0

    await manager.broadcast_json({
        "type": "deck",
        "deck_id": deck_id,
    })

    await manager.say(
        f"{name} picked {title}: {len(questions)} questions."
    )

    await send_question()


async def end_round():
    """The last question is over."""
    await manager.say(
        "That's the last question. Pick a deck to play again."
    )


async def skip_question(name: str):
    q = manager.current_question()

    if q is None:
        return

    manager.current += 1

    await manager.say(
        f"{name} skipped. The answer was: {q['answer']}"
    )

    await send_question()

    if manager.current_question() is None:
        await end_round()


@router.websocket("")
async def ws_endpoint(ws: WebSocket, name: str = ""):
    name = name.strip()[:20]

    if not name:
        await ws.accept()
        await ws.close(code=4000, reason="A name is required")
        return

    if not await manager.connect(ws, name):
        return

    await manager.send_json(
        ws,
        {"type": "decks", "decks": public_decks()}
    )

    try:
        while True:
            message = await ws.receive_json()
            kind = message.get("type")

            if kind == "chat":
                text = str(message.get("text", "")).strip()
                if text:
                    await manager.broadcast_json({
                        "type": "chat",
                        "name": name,
                        "text": text
                    })

            elif kind == "start":
                await manager.broadcast_json({"type": "start"})
                await manager.say("Welcome! Pick a deck from the menu to begin.")

            elif kind == "deck":
                await pick_deck(name, message.get("deck_id"))

            elif kind == "next":
                await skip_question(name)


    except WebSocketDisconnect:
        pass

    finally:
        await manager.disconnect(ws)
