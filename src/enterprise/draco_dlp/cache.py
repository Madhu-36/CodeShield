import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def dlp_pattern_cache(maxsize: int = 256) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Bounded LRU wrapper for repeated terminal output DLP scans."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
