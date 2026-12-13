import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def entropy_score_cache(maxsize: int = 512) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Bounded LRU memoizer for repeated Shannon entropy computations."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
