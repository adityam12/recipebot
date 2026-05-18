from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # --- Mem0 ---
    mem0_api_key: str

    # --- Gemini ---
    gemini_api_key: str
    gemini_model: str = "models/gemini-2.5-flash"

    # --- Memory behaviour ---
    memory_top_k: int = 10      # how many memories to recall per search
    memory_cap: int = 3         # max memories stored per category per user

    # --- Conversation history ---
    history_cap: int = 3        # max conversation turns kept in session history

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
