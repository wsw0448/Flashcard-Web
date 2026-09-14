from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


app = FastAPI()

templates = Jinja2Templates(directory="templates")

fake_users = {
    	1: {"id": 1, "email": "alice@example.com",   "display_name": "Alice"},
    	2: {"id": 2, "email": "bob@example.com",     "display_name": "Bob"},
    	3: {"id": 3, "email": "carol@example.com",   "display_name": "Carol"},
	4: {"id": 4, "email": "jim@example.com",   "display_name": "Jim"},
}
 
fake_cards = {
    1: {"id": 1, "front": "What is a list?",              "back": "An ordered, mutable sequence of items."},
    2: {"id": 2, "front": "What is a tuple?",             "back": "An ordered, immutable sequence of items."},
    3: {"id": 3, "front": "What is a dictionary?",        "back": "A collection of key-value pairs."},
    4: {"id": 4, "front": "What is a list comprehension?","back": "[expr for item in iterable if condition]"},
    5: {"id": 5, "front": "What does GET do?",            "back": "Retrieves a resource without modifying it."},
    6: {"id": 6, "front": "What does POST do?",           "back": "Creates a new resource on the server."},
    7: {"id": 7, "front": "What does idempotent mean?",   "back": "Sending the same request multiple times has the same effect as sending it once."},
    8: {"id": 8, "front": "What is a primary key?",       "back": "A column that uniquely identifies each row in a table."},
    9: {"id": 9, "front": "What is a foreign key?",       "back": "A column that references the primary key of another table."},
   10: {"id":10, "front": "What is a Promise?",           "back": "An object representing the eventual completion or failure of an async operation."},
   11: {"id":11, "front": "What does async/await do?",    "back": "Allows you to write asynchronous code that reads like synchronous code."},
}


@app.get("/")
def read_root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"title": "Flashcard App"}
    )


# USERS ROUTES
@app.get("/users")
def get_users():
    return list(fake_users.values())


# Post
@app.post("/users", status_code=201)
def create_user(email: str, display_name: str):
    new_id = max(fake_users.keys()) + 1
    new_user = {"id": new_id, "email": email, "display_name": display_name}
    fake_users[new_id] = new_user
    return new_user


# Get
@app.get("/users/{user_id}")
def get_user(user_id: int):
    if user_id not in fake_users:
        raise HTTPException(status_code=404, detail="User not found")
    return fake_users[user_id]



# Card
@app.get("/cards")
def get_cards():
    return list(fake_cards.values())


@app.post("/cards", status_code=201)
def create_card(email: str, display_name: str):
    new_id = max(fake_cards.keys()) + 1
    new_card = {"id": new_id, "front": str, "back": str}
    fake_cards[new_id] = new_card
    return new_card


@app.get("/cards/{card_id}")
def get_card(card_id: int):
    if card_id not in fake_cards:
        raise HTTPException(status_code=404, detail="Card not found")
    return fake_cards[card_id]


