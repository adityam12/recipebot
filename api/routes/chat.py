from fastapi import APIRouter, HTTPException
from chat_service.schemas import ChatRequest, ChatResponse
from chat_service import service as chat_service

router = APIRouter()


@router.post("/", response_model=ChatResponse, summary="Send a message to RecipeBot")
def send_message(request: ChatRequest) -> ChatResponse:
    """
    Send a message and receive a memory-aware recipe response.

    - **user_id**: Identifies the user across all sessions.
    - **message**: The user's message.
    - **history**: Last N conversation turns from this session.
      The CLI manages this automatically.
    """
    try:
        return chat_service.chat(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
