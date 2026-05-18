import httpx
from core.config import get_settings

BASE_URL = "http://localhost:8000"

BANNER = """
╔═══════════════════════════════════════╗
║        🍳  RecipeBot  🍳              ║
║  Your personal recipe assistant       ║
║  with memory that never forgets you   ║
╚═══════════════════════════════════════╝
Type !memories to see what I know about you.
Type !forget   to wipe your memories.
Type !quit     to exit.
"""

ONBOARDING_PROMPT = """
Hey! Before we get started, do you have any allergies
or dietary preferences I should know about?
(Type them in, or press Enter to skip — we'll learn as we go)
"""


def _check_is_new_user(user_id: str) -> bool:
    """
    Calls GET /memories/{user_id} to check if this user
    has any stored memories. Zero memories = new user.
    """
    response = httpx.get(f"{BASE_URL}/memories/{user_id}")
    response.raise_for_status()
    return response.json()["total_memories"] == 0


def _send_message(user_id: str, message: str, history: list[dict]) -> dict:
    """POST /chat with the current message and session history."""
    payload = {
        "user_id": user_id,
        "message": message,
        "history": history,
    }
    response = httpx.post(f"{BASE_URL}/chat/", json=payload, timeout=30.0)
    response.raise_for_status()
    return response.json()


def _show_memories(user_id: str) -> None:
    """GET /memories/{user_id} and pretty-print grouped by category."""
    response = httpx.get(f"{BASE_URL}/memories/{user_id}")
    response.raise_for_status()
    data = response.json()

    if data["total_memories"] == 0:
        print("\n🧠 I don't know anything about you yet!\n")
        return

    print(f"\n🧠 Here's what I remember about you ({data['total_memories']} memories):")
    for category, items in data["categories"].items():
        label = category.replace("_", " ").title()
        print(f"\n  {label}:")
        for item in items:
            print(f"    • {item}")
    print()


def _forget_memories(user_id: str) -> None:
    """DELETE /memories/{user_id} and confirm to the user."""
    response = httpx.delete(f"{BASE_URL}/memories/{user_id}")
    response.raise_for_status()
    print("\n🗑️  Done — I've forgotten everything about you. Fresh start!\n")


def _trim_history(history: list[dict], cap: int) -> list[dict]:
    """
    Keep only the last `cap` turns (each turn = 2 messages).
    Oldest turns are dropped first to stay within the cap.
    """
    max_messages = cap * 2
    return history[-max_messages:] if len(history) > max_messages else history


def run() -> None:
    settings = get_settings()
    print(BANNER)

    # --- Session start: get user ID ---
    user_id = input("Enter your user ID: ").strip()
    while not user_id:
        user_id = input("User ID cannot be empty. Try again: ").strip()

    # Check once and reuse — avoids two identical API calls
    is_new_user = _check_is_new_user(user_id)

    print(f"\nWelcome back, {user_id}!\n" if not is_new_user
          else f"\nNice to meet you, {user_id}!\n")

    history: list[dict] = []

    # --- Onboarding for new users ---
    if is_new_user:
        print(ONBOARDING_PROMPT)
        onboarding_input = input("You: ").strip()

        if onboarding_input:
            result = _send_message(user_id, onboarding_input, history=[])
            print(f"\n🤖 RecipeBot: {result['reply']}\n")
            history = [
                {"role": "user", "content": onboarding_input},
                {"role": "assistant", "content": result["reply"]},
            ]
        else:
            print("\n🤖 RecipeBot: No worries — just ask me anything!\n")

    # --- Main chat loop ---
    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n👋 See you next time!\n")
            break

        if not user_input:
            continue

        # --- Special commands ---
        if user_input.lower() == "!quit":
            print("\n👋 See you next time!\n")
            break

        if user_input.lower() == "!memories":
            _show_memories(user_id)
            continue

        if user_input.lower() == "!forget":
            confirm = input("Are you sure? This cannot be undone. (yes/no): ").strip().lower()
            if confirm == "yes":
                _forget_memories(user_id)
                history = []    # clear session history too
            else:
                print("Cancelled.\n")
            continue

        # --- Send message ---
        try:
            result = _send_message(user_id, user_input, history)
        except httpx.HTTPError as exc:
            print(f"\n⚠️  Could not reach the API: {exc}\n")
            continue

        print(f"\n🤖 RecipeBot: {result['reply']}\n")

        # --- Show all eviction notifications ---
        for notification in result.get("notifications", []):
            print(f"⚠️  {notification}\n")

        # --- Update history and trim to cap ---
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": result["reply"]})
        history = _trim_history(history, cap=settings.history_cap)


if __name__ == "__main__":
    run()
