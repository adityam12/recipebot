from core.constants import MemoryCategory
from mem0_client import operations
from user_service.schemas import UserSession, UserMemorySummary


def initialize_session(user_id: str) -> UserSession:
    """
    Called at the start of every session.

    Checks Mem0 for existing memories tied to this user_id.
    If none exist, marks them as a new user — the caller
    (CLI) uses this to decide whether to show the onboarding prompt.

    This function only detects and reports — it makes no decisions.
    The CLI decides what to show based on is_new_user.
    """
    existing_memories = operations.get_all(user_id)
    is_new_user = len(existing_memories) == 0

    return UserSession(
        user_id=user_id,
        is_new_user=is_new_user,
    )


def get_memory_summary(user_id: str) -> UserMemorySummary:
    """
    Builds a grouped summary of everything Mem0 knows about this user.
    Organised by category for readability.
    Used by the GET /memories/{user_id} endpoint.
    """
    all_memories = operations.get_all(user_id)

    # Initialise all categories as empty lists
    grouped: dict[str, list[str]] = {
        category.value: [] for category in MemoryCategory
    }

    for memory in all_memories:
        category = memory.get("metadata", {}).get("category")
        text = memory.get("memory", "")
        if category and category in grouped and text:
            grouped[category].append(text)

    # Drop empty categories — no need to return blank lists
    grouped = {k: v for k, v in grouped.items() if v}

    return UserMemorySummary(
        user_id=user_id,
        total_memories=len(all_memories),
        categories=grouped,
    )
