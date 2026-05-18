from core.config import get_settings
from core.constants import MemoryCategory, MEMORY_CAP_MESSAGE
from mem0_client import operations


def enforce_cap(user_id: str, category: MemoryCategory) -> str | None:
    """
    Enforce the per-category memory cap for a user.

    Called AFTER a new memory is stored — so the new memory is always
    safe. If the category is over the cap, the oldest entry is deleted.

    Steps:
    1. Fetch all memories for the user
    2. Filter to the given category
    3. If count exceeds cap, sort by created_at and delete the oldest
    4. Return a user-facing notification if something was evicted, else None

    Why return a string instead of printing?
    The caller (chat_service) decides how to surface it — keeps this
    function ignorant of the interface layer.
    """
    cap = get_settings().memory_cap

    all_memories = operations.get_all(user_id)

    # Filter to just this category using the metadata tag set during add()
    category_memories = [
        m for m in all_memories
        if m.get("metadata", {}).get("category") == category.value
    ]

    if len(category_memories) <= cap:
        return None

    # Sort ascending by created_at — oldest first
    sorted_memories = sorted(
        category_memories,
        key=lambda m: m.get("created_at", ""),
    )

    oldest = sorted_memories[0]
    operations.delete(oldest["id"])

    return MEMORY_CAP_MESSAGE.format(
        category=category.value.replace("_", " ")
    )
