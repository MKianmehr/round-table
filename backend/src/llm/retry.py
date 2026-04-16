from collections.abc import Awaitable, Callable

from tenacity import AsyncRetrying, stop_after_attempt, wait_exponential

from src.llm.config import get_settings


async def with_retry[T](fn: Callable[[], Awaitable[T]]) -> T:
    """Run `fn` under the project retry policy. Re-raises the last exception on exhaustion."""
    s = get_settings()
    retrier = AsyncRetrying(
        reraise=True,
        stop=stop_after_attempt(s.LLM_RETRY_ATTEMPTS),
        wait=wait_exponential(
            multiplier=s.LLM_RETRY_MIN_WAIT_SECONDS,
            max=s.LLM_RETRY_MAX_WAIT_SECONDS,
        ),
    )
    async for attempt in retrier:
        with attempt:
            return await fn()
    raise RuntimeError("unreachable: AsyncRetrying(reraise=True) must return or raise")
