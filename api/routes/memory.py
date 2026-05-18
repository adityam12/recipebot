from fastapi import APIRouter, HTTPException
from user_service.schemas import UserMemorySummary
from user_service import service as user_service
from mem0_client import operations

router = APIRouter()

# TODO: Both endpoints below are currently unauthenticated.
# Any caller who knows a user_id can inspect or delete that user's memories.
# In production this must sit behind an authentication layer
# (e.g. JWT validation, API key scoping) to ensure users can
# only access their own data. Marked as a known gap for this demo.


@router.get(
    "/{user_id}",
    response_model=UserMemorySummary,
    summary="Inspect all memories for a user",
)
def get_memories(user_id: str) -> UserMemorySummary:
    """
    Returns everything RecipeBot remembers about this user,
    grouped by category. Useful for transparency and debugging.
    """
    try:
        return user_service.get_memory_summary(user_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.delete(
    "/{user_id}",
    summary="Delete all memories for a user",
)
def delete_memories(user_id: str) -> dict:
    """
    Wipes everything RecipeBot knows about this user.
    Acts as a privacy-compliant 'forget me' endpoint.
    """
    try:
        operations.delete_all(user_id)
        return {"message": f"All memories for '{user_id}' have been deleted."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
