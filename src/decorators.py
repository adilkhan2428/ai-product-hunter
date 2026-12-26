import asyncio
import functools
import logging
import time
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)


def measure_time(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        try:
            return await func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            logger.info("%s took %.2fs", func.__name__, elapsed)
    return wrapper


def retry_async(retries: int = 3, delay: float = 1.2):
    def decorator(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_error: Exception | None = None
            for attempt in range(1, retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as exc:
                    last_error = exc
                    if attempt == retries:
                        break
                    await asyncio.sleep(delay * attempt)
            raise RuntimeError(f"{func.__name__} failed after {retries} attempts: {last_error}") from last_error
        return wrapper
    return decorator