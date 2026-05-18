from pydantic import BaseModel


class Message(BaseModel):
    role: str       # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    user_id: str
    message: str
    history: list[Message] = []


class ChatResponse(BaseModel):
    reply: str
    # All eviction notifications from this turn.
    # Empty list means no memories were dropped.
    # Critical: allergy evictions must always be surfaced to the user.
    notifications: list[str] = []
