from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from realtime.ws_manager import manager
from realtime.trivia import load_deck, public_decks, normalize

import random
import asyncio

router = APIRouter()
answer_locked = False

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
    global answer_locked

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
    manager.scores = {}


    await manager.broadcast_json({"type": "deck", "deck_id": deck_id})
    await manager.say(f"{name} picked {title}: {len(questions)} questions.")
    await manager.broadcast_json({"type": "scores", "scores": manager.scores})
    await send_question()



async def end_round():
    """The last question is over: announce the final rankings."""

    rankings = [
        {
            "name": name,
            "score": manager.scores.get(name, 0),
        }
        for name in manager.player_names()
    ]

    random.shuffle(rankings)
    rankings.sort(key=lambda player: player["score"], reverse=True)

    if not manager.scores:
        await manager.say(
            "That's the last question, and nobody scored. Pick a deck to play again."
        )
    else:
        best = max(manager.scores.values())

        winners = [
            name
            for name, score in manager.scores.items()
            if score == best
        ]

        if len(winners) == 1:
            result = f"{winners[0]} wins!"
        else:
            result = "It's a tie between " + " and ".join(winners) + "!"

        await manager.say(
            f"That's the last question. {result} Pick a deck to play again."
        )

    await manager.broadcast_json({
        "type": "round_over",
        "rankings": rankings,
    })



async def check_answer(ws: WebSocket, name: str, guess: str):
    global answer_locked

    q = manager.current_question()

    if q is None or answer_locked:
        return

    if normalize(guess) != normalize(q["answer"]):
        await manager.send_json(
            ws,
            {"type": "result", "correct": False}
        )
        return

    # Lock the question so nobody else can answer or skip.
    answer_locked = True

    # Give points to the first player who answered correctly.
    manager.scores[name] = manager.scores.get(name, 0) + q["points"]

    await manager.send_json(
        ws,
        {"type": "result", "correct": True}
    )

    # Announce the correct answer to everyone.
    await manager.broadcast_json({
        "type": "answer_correct",
        "name": name,
        "answer": q["answer"],
        "points": q["points"],
    })

    await manager.say(
        f"{name} got it: {q['answer']} (+{q['points']})"
    )

    await manager.broadcast_json({
        "type": "scores",
        "scores": manager.scores,
    })

    # Keep the answer screen visible for 3 seconds.
    await asyncio.sleep(3)

    # Move to the next question.
    manager.current += 1
    answer_locked = False

    if manager.current_question() is None:
        await end_round()
    else:
        await send_question()


async def skip_question(name: str):

    if answer_locked:
        return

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

            elif kind == "answer":
                await check_answer(ws, name, str(message.get("text", "")))

    except WebSocketDisconnect:
        pass

    finally:
        await manager.disconnect(ws)
