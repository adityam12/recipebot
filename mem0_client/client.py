from mem0 import MemoryClient
from core.config import get_settings

_client: MemoryClient | None = None


def get_client() -> MemoryClient:
    """
    Returns the shared MemoryClient instance.
    Initialised once on first call, reused everywhere after.
    If we ever swap Mem0 for another provider, this is the only place that changes.
    """
    global _client
    if _client is None:
        settings = get_settings()
        _client = MemoryClient(api_key=settings.mem0_api_key)
    return _client
