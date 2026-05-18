from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api.routes import chat, memory, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("RecipeBot API starting...")
    yield
    print("RecipeBot API shutting down.")


app = FastAPI(
    title="RecipeBot",
    description=(
        "A personalized recipe assistant with persistent memory. "
        "Powered by Mem0 and OpenAI."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, tags=["Health"])
app.include_router(chat.router, prefix="/chat", tags=["Chat"])
app.include_router(memory.router, prefix="/memories", tags=["Memory"])
