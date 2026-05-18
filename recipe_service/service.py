import json
import google.generativeai as genai
from core.config import get_settings
from core.constants import MemoryCategory
from recipe_service.schemas import RecipeContext
from recipe_service.prompts import build_system_prompt

# Tracks whether genai.configure() has been called.
# Only needs to happen once per process.
_configured = False

EXTRACTION_PROMPT = """
Given this conversation exchange between a user and a recipe assistant,
extract any facts about the user worth remembering for future conversations.

Categorize each fact as exactly one of:
- allergies             : ingredients the user is allergic to
- dietary_restrictions  : lifestyle or religious food rules (vegetarian, halal, etc.)
- cuisine_preferences   : cuisines they love or hate
- ingredient_dislikes   : ingredients they simply don't like
- recipes_liked         : recipes or dishes they enjoyed
- recipes_disliked      : recipes or dishes they did not enjoy

User said: "{user_message}"
Assistant said: "{assistant_reply}"

Return ONLY a valid JSON array. Each item must have "category" and "fact" fields.
If no memorable facts are present, return an empty array.

Example output:
[
  {{"category": "allergies", "fact": "allergic to peanuts"}},
  {{"category": "cuisine_preferences", "fact": "loves Italian food"}}
]
"""


def _ensure_configured() -> None:
    """
    Configure the Gemini SDK with the API key.
    Called lazily — runs once on first use, no-ops on every call after.
    """
    global _configured
    if not _configured:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        _configured = True


def _get_model(system_instruction: str) -> genai.GenerativeModel:
    """
    Create a GenerativeModel with the given system instruction.

    In Gemini, the system prompt is baked into the model at creation
    time via system_instruction — unlike OpenAI where it's passed as
    a message. A new model instance is created per call since the
    system prompt varies based on each user's memory context.
    GenerativeModel is lightweight to instantiate so this is fine.
    """
    _ensure_configured()
    settings = get_settings()
    return genai.GenerativeModel(
        model_name=settings.gemini_model,
        system_instruction=system_instruction,
    )


def _to_gemini_history(history: list[dict]) -> list[dict]:
    """
    Convert OpenAI-style history to Gemini format.

    Differences:
    - OpenAI uses "assistant" as the role name; Gemini uses "model"
    - Gemini wraps message content in a "parts" list

    This conversion is internal to recipe_service — no other module
    knows or cares that Gemini uses different role naming.
    """
    gemini_history = []
    for msg in history:
        role = "model" if msg["role"] == "assistant" else "user"
        gemini_history.append({
            "role": role,
            "parts": [msg["content"]],
        })
    return gemini_history


def generate(
    user_message: str,
    context: RecipeContext,
    history: list[dict],
) -> str:
    """
    Generate a recipe response for the user's message.

    Builds a memory-aware system prompt from the user's Mem0 context
    and passes it as Gemini's system_instruction. Injects the session
    conversation history so the model understands what was said earlier
    this session, then calls Gemini.

    Flow:
        system_instruction  <- long-term memory injected here
        history             <- what was said this session (capped)
        user_message        <- what the user just said
    """
    system_prompt = build_system_prompt(context)
    model = _get_model(system_prompt)

    gemini_history = _to_gemini_history(history)
    chat = model.start_chat(history=gemini_history)
    response = chat.send_message(user_message)

    return response.text.strip()


def extract_memories(
    user_message: str,
    assistant_reply: str,
) -> list[tuple[str, MemoryCategory]]:
    """
    Extract categorized facts from a conversation turn using Gemini.

    Makes a lightweight Gemini call asking the model to identify
    anything worth remembering — allergies, preferences, liked/disliked
    recipes — and map each to one of our MemoryCategory values.

    Returns a list of (fact, category) pairs ready to be stored in Mem0.
    Returns an empty list if nothing memorable was said this turn.

    On malformed JSON: logs a warning and returns empty rather than
    crashing the chat turn — the conversation continues unaffected.
    """
    # No system instruction needed for extraction — the prompt is self-contained
    _ensure_configured()
    settings = get_settings()
    model = genai.GenerativeModel(model_name=settings.gemini_model)

    prompt = EXTRACTION_PROMPT.format(
        user_message=user_message,
        assistant_reply=assistant_reply,
    )

    response = model.generate_content(prompt)
    raw = response.text.strip()

    try:
        extracted = json.loads(raw)
    except json.JSONDecodeError:
        print(f"[WARNING] Memory extraction returned invalid JSON: {raw}")
        return []

    results = []
    valid_categories = {c.value for c in MemoryCategory}

    for item in extracted:
        category_str = item.get("category", "")
        fact = item.get("fact", "").strip()

        if fact and category_str in valid_categories:
            results.append((fact, MemoryCategory(category_str)))

    return results
