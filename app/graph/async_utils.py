"""在同步代码（含 LangGraph 节点、FastAPI 同步路由线程）中安全运行协程。"""

import asyncio
import concurrent.futures
import logging
from typing import Any, Coroutine, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


def run_coroutine_sync(coro: Coroutine[Any, Any, T]) -> T:
    """
    在必要时于独立线程中运行协程，避免在已存在事件循环的上下文中调用 asyncio.run 失败。
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    logger.debug("Running coroutine in a fresh thread loop (nested event loop context).")

    def _runner() -> T:
        return asyncio.run(coro)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_runner).result()
