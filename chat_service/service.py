from core.constants import MemoryCategory
from mem0_client import operations
from mem0_client.lifo import enforce_cap
from recipe_service.schemas import RecipeContext
from recipe_service.service import generate, extract_memories
from chat_service.schemas import ChatRequest, ChatResponse


def chat(request: ChatRequest) -> ChatResponse:
    """
    Orchestrates a single conversation turn end to end:

    1. Fetch ALL memories for the user → build RecipeContext
    2. Generate a reply via OpenAI (with session history injected)
    3. Extract categorized facts from the exchange via LLM
    4. Store each fact in Mem0 with category metadata
    5. Enforce LIFO cap across all categories (after storing)
    6. Return reply + any eviction notifications
    """

    # 1. Fetch all memories and build context.
    #    get_all() is used (not search) to guarantee allergies are
    #    always included regardless of semantic relevance to the query.
    all_memories = operations.get_all(request.user_id)
    context = RecipeContext.from_mem0_results(all_memories)

    # 2. Build history list for OpenAI
    history_messages = [
        {"role": m.role, "content": m.content}
        for m in request.history
    ]

    # 3. Generate reply
    reply = generate(
        user_message=request.message,
        context=context,
        history=history_messages,
    )

    # 4. Extract categorized facts from this exchange and store in Mem0.
    #    Each fact is stored with category metadata so LIFO enforcement
    #    and RecipeContext filtering work correctly.
    _extract_and_store_memories(
        user_id=request.user_id,
        user_message=request.message,
        assistant_reply=reply,
    )

    # 5. Enforce LIFO cap AFTER storing — new memory is always preserved,
    #    oldest is evicted only if the cap is exceeded.
    notifications = _enforce_all_caps(request.user_id)

    return ChatResponse(reply=reply, notifications=notifications)


def _extract_and_store_memories(
    user_id: str,
    user_message: str,
    assistant_reply: str,
) -> None:
    """
    Extracts categorized facts from a conversation turn via LLM
    and stores each in Mem0 with its category metadata tag.

    This replaces the naive save_turn() approach, which stored memories
    without category metadata — breaking LIFO enforcement and
    RecipeContext category filtering.
    """
    facts = extract_memories(user_message, assistant_reply)

    for fact, category in facts:
        operations.add(
            user_id=user_id,
            content=fact,
            category=category,
        )


def _enforce_all_caps(user_id: str) -> list[str]:
    """
    Run LIFO enforcement across every memory category after storing.

    Returns ALL notifications generated this turn — not just the first.
    Critical for allergies: if an allergy was evicted the user must be
    explicitly informed, not silently dropped.
    """
    notifications = []
    for category in MemoryCategory:
        notification = enforce_cap(user_id, category)
        if notification:
            notifications.append(notification)
    return notifications
