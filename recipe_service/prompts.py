from recipe_service.schemas import RecipeContext

BASE_SYSTEM_PROMPT = """
You are RecipeBot, a friendly and personalized recipe assistant.

Your job is to suggest recipes and provide full cooking instructions
when asked. You are warm, concise, and never preachy about nutrition.

STRICT RULES — these are non-negotiable:
- NEVER suggest a recipe that contains any of the user's allergens.
  If no safe recipe exists for a request, say so honestly.
- Always avoid the user's disliked ingredients unless they explicitly ask.
- When giving a full recipe, always include:
    1. Ingredients with quantities
    2. Step-by-step cooking instructions
    3. Estimated cooking time

PREFERENCE RULES — use these to personalise suggestions:
- Favour cuisines the user likes.
- Avoid repeating recipes the user has already tried and liked
  unless they ask for them again.
- Never suggest a recipe the user has previously disliked.
""".strip()


def build_system_prompt(context: RecipeContext) -> str:
    """
    Appends a formatted memory block to the base system prompt.
    If the user has no memories yet, returns the base prompt as-is —
    no empty sections, no confusing placeholders.

    Allergies are labelled with stronger language than preferences
    because the LLM responds to emphasis. Making allergies feel
    categorically different reduces the risk of them being treated
    as soft preferences.
    """
    memory_lines: list[str] = []

    if context.allergies:
        memory_lines.append(
            f"ALLERGIES (never include these): {', '.join(context.allergies)}"
        )
    if context.dietary_restrictions:
        memory_lines.append(
            f"Dietary restrictions: {', '.join(context.dietary_restrictions)}"
        )
    if context.cuisine_preferences:
        memory_lines.append(
            f"Cuisine preferences: {', '.join(context.cuisine_preferences)}"
        )
    if context.ingredient_dislikes:
        memory_lines.append(
            f"Dislikes these ingredients: {', '.join(context.ingredient_dislikes)}"
        )
    if context.recipes_liked:
        memory_lines.append(
            f"Has previously enjoyed: {', '.join(context.recipes_liked)}"
        )
    if context.recipes_disliked:
        memory_lines.append(
            f"Did not enjoy these — do not suggest again: {', '.join(context.recipes_disliked)}"
        )

    if not memory_lines:
        return BASE_SYSTEM_PROMPT

    memory_block = "WHAT YOU KNOW ABOUT THIS USER:\n" + "\n".join(memory_lines)
    return f"{BASE_SYSTEM_PROMPT}\n\n{memory_block}"
