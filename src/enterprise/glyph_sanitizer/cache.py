import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def glyph_scan_cache(maxsize: int = 256) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Cache repeated Unicode sanitization checks using a bounded LRU cache."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
