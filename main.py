from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from api.routes import router as api_router
from web.routes import router as web_router

from realtime.ws import router as websockets_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(api_router, prefix="/api")
app.include_router(web_router)
app.include_router(websockets_router, prefix="/ws")  # Add this line to include the WebSocket router
