import functools
from typing import Callable, TypeVar

T = TypeVar("T")


def package_score_cache(maxsize: int = 256) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Memoize repeated dependency typosquatting inspections cleanly."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        return functools.lru_cache(maxsize=maxsize)(func)

    return decorator
