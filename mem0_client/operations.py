from core.constants import MemoryCategory
from mem0_client.client import get_client


def add(user_id: str, content: str, category: MemoryCategory) -> None:
    """
    Store a single categorized memory fact for a user.

    Every memory stored through this function is tagged with a category
    in its metadata. This is what makes LIFO enforcement and
    category-based filtering in RecipeContext possible.
    """
    client = get_client()
    messages = [{"role": "user", "content": content}]
    client.add(
        messages,
        user_id=user_id,
        metadata={"category": category.value},
    )


def search(user_id: str, query: str, top_k: int) -> list[dict]:
    """
    Recall memories semantically relevant to the query for this user.
    Returns a list of memory dicts from Mem0.
    """
    client = get_client()
    response = client.search(
        query,
        user_id=user_id,
        limit=top_k,
    )
    # Mem0 SDK may return a list directly or a dict with a "results" key
    if isinstance(response, list):
        return response
    return response.get("results", [])


def get_all(user_id: str) -> list[dict]:
    """
    Fetch every memory stored for this user across all categories.

    Used by:
    - lifo.py      → to count and enforce per-category caps
    - user_service → to build the UserMemorySummary
    - chat_service → to build RecipeContext before each reply

    We fetch all rather than searching because:
    1. Total memories are bounded by cap (max 18 across 6 categories)
    2. Allergies must always be included regardless of semantic relevance
    """
    client = get_client()
    response = client.get_all(user_id=user_id)
    # Mem0 SDK may return a list directly or a dict with a "results" key
    if isinstance(response, list):
        return response
    return response.get("results", [])


def delete(memory_id: str) -> None:
    """Delete a single memory by its Mem0 ID. Used by lifo.py."""
    client = get_client()
    client.delete(memory_id)


def delete_all(user_id: str) -> None:
    """
    Wipe every memory for a user.
    Called by the DELETE /memories/{user_id} endpoint.
    """
    client = get_client()
    client.delete_all(user_id=user_id)