import functools
import hashlib
from typing import Callable, TypeVar

T = TypeVar("T")


def ast_digest_cache(maxsize: int = 256) -> Callable[[Callable[[str], T]], Callable[[str], T]]:
    """Bounded LRU memoizer keying AST audit evaluations cleanly."""

    def decorator(func: Callable[[str], T]) -> Callable[[str], T]:
        cached_by_digest = functools.lru_cache(maxsize=maxsize)(
            lambda digest, src: func(src)
        )

        @functools.wraps(func)
        def wrapper(source_code: str) -> T:
            digest = hashlib.sha256((source_code or "").encode("utf-8")).hexdigest()
            return cached_by_digest(digest, source_code)

        wrapper.cache_info = cached_by_digest.cache_info  # type: ignore[attr-defined]
        wrapper.cache_clear = cached_by_digest.cache_clear  # type: ignore[attr-defined]
        return wrapper

    return decorator
