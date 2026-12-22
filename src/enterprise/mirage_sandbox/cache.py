import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def overlay_digest_cache(maxsize: int = 256) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Bounded LRU cache for immutable overlay digest evaluations."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
