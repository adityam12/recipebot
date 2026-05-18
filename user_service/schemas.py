from pydantic import BaseModel


class UserSession(BaseModel):
    user_id: str
    is_new_user: bool


class UserMemorySummary(BaseModel):
    user_id: str
    total_memories: int
    categories: dict[str, list[str]]
    # Example:
    # {
    #   "allergies": ["allergic to peanuts"],
    #   "cuisine_preferences": ["loves Italian food"],
    # }
