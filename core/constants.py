from enum import Enum


class MemoryCategory(str, Enum):
    ALLERGIES            = "allergies"
    DIETARY_RESTRICTIONS = "dietary_restrictions"
    CUISINE_PREFERENCES  = "cuisine_preferences"
    INGREDIENT_DISLIKES  = "ingredient_dislikes"
    RECIPES_LIKED        = "recipes_liked"
    RECIPES_DISLIKED     = "recipes_disliked"


# Displayed to the user when a memory is dropped due to the cap.
# Formatted with the category name at runtime.
MEMORY_CAP_MESSAGE = (
    "Just so you know, I've updated your {category} preferences "
    "— I'll focus on your most recent ones going forward."
)
