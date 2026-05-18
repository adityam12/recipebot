from pydantic import BaseModel
from core.constants import MemoryCategory


class RecipeContext(BaseModel):
    """
    Structured representation of a user's memories,
    ready to be injected into the system prompt.

    Built from raw Mem0 results before each LLM call.
    Keeps prompt-building logic out of the generation function itself.
    """
    allergies: list[str] = []
    dietary_restrictions: list[str] = []
    cuisine_preferences: list[str] = []
    ingredient_dislikes: list[str] = []
    recipes_liked: list[str] = []
    recipes_disliked: list[str] = []

    @classmethod
    def from_mem0_results(cls, memories: list[dict]) -> "RecipeContext":
        """
        Build a RecipeContext from a raw Mem0 memory list.
        Each memory dict is expected to have a metadata.category field
        set during operations.add().
        """
        grouped: dict[str, list[str]] = {
            category.value: [] for category in MemoryCategory
        }

        for memory in memories:
            category = memory.get("metadata", {}).get("category")
            text = memory.get("memory", "")
            if category and category in grouped and text:
                grouped[category].append(text)

        return cls(**grouped)
