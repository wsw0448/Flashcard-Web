from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from api.routes import router as api_router
from web.routes import router as web_router

from realtime.ws import router as websockets_router
from caching import STATIC_DIR, static_version

from fastapi.responses import FileResponse
from pathlib import Path

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)

TRIVIA_DIR = Path(__file__).parent / "trivia" / "dist"

@app.get("/trivia")
@app.get("/trivia/")
async def trivia_page():
    return FileResponse(TRIVIA_DIR / "index.html")

app.mount("/trivia", StaticFiles(directory=TRIVIA_DIR, html=True), name="trivia",)

@app.middleware("http")
async def cache_headers(request: Request, call_next):
    """Tell the browser how long it may keep each file."""
    response = await call_next(request)

    if response.status_code >= 400:
        return response

    path = request.url.path

    if path.startswith("/static/"):
        name = path.removeprefix("/static/")

        if request.query_params.get("v") == static_version(name):
            response.headers["Cache-Control"] = "max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"

    return response


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

app.include_router(api_router, prefix="/api")
app.include_router(web_router)
app.include_router(websockets_router, prefix="/ws")
