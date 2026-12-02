import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def egress_decision_cache(maxsize: int = 512) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Wrap pure egress evaluation functions with a bounded LRU lookup cache."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        cached_fn = functools.lru_cache(maxsize=maxsize)(func)
        return cached_fn

    return decorator
