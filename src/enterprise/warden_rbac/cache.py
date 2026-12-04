import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def rbac_decision_cache(maxsize: int = 256) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Cache deterministic RBAC authorization evaluations using a bounded LRU."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
