import asyncio
import atexit
import os
import time
import logging
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from enum import StrEnum
from typing import Any

logger = logging.getLogger(__name__)


class ExecutionMode(StrEnum):
    THREAD = "thread"
    PROCESS_POOL = "process_pool"


class HybridCPUExecutor:
    """Chooses thread offload for small batches and process workers for large CPU batches."""

    def __init__(self, process_threshold: int = 500, max_workers: int | None = None) -> None:
        self.process_threshold = process_threshold
        self.max_workers = max_workers or max(1, os.cpu_count() or 1)
        self._process_pool: ProcessPoolExecutor | None = None
        self._rebuild_count = 0
        self._last_rebuild_time = 0.0

    def select_mode(self, batch_size: int) -> ExecutionMode:
        if batch_size <= self.process_threshold:
            return ExecutionMode.THREAD
        return ExecutionMode.PROCESS_POOL

    async def execute(
        self,
        texts: Sequence[str],
        config_payload: dict[str, Any],
        thread_worker: Callable[[list[str], dict[str, Any]], list[dict[str, Any]]],
        process_worker: Callable[[list[str], dict[str, Any]], list[dict[str, Any]]],
    ) -> tuple[ExecutionMode, list[dict[str, Any]]]:
        text_list = list(texts)
        mode = self.select_mode(len(text_list))

        if mode == ExecutionMode.THREAD:
            return mode, await asyncio.to_thread(thread_worker, text_list, config_payload)

        loop = asyncio.get_running_loop()
        
        for attempt in range(2):
            try:
                pool = self._get_process_pool()
                chunks = _chunk_texts(text_list, min(self.max_workers, max(1, len(text_list))))
                futures = [
                    loop.run_in_executor(pool, process_worker, chunk, config_payload)
                    for chunk in chunks
                ]
                chunk_results = await asyncio.gather(*futures)
                return mode, [item for chunk in chunk_results for item in chunk]
            except BrokenProcessPool as e:
                logger.error(f"BrokenProcessPool detected on attempt {attempt+1}. Rebuilding pool.")
                self.shutdown()
                
                # Circuit Breaker Logic
                now = time.time()
                if now - self._last_rebuild_time > 3600:
                    self._rebuild_count = 0
                self._rebuild_count += 1
                self._last_rebuild_time = now
                
                if self._rebuild_count > 10:
                    logger.critical("ProcessPool Rebuild Circuit Breaker tripped (>10 rebuilds/hr).")
                    raise RuntimeError("ProcessPool Circuit Breaker Tripped") from e
                    
                if attempt == 1:
                    raise e
        
        return mode, []

    def shutdown(self) -> None:
        if self._process_pool is not None:
            self._process_pool.shutdown(wait=True, cancel_futures=True)
            self._process_pool = None

    def _get_process_pool(self) -> ProcessPoolExecutor:
        if self._process_pool is None:
            self._process_pool = ProcessPoolExecutor(max_workers=self.max_workers)
        return self._process_pool


def _chunk_texts(texts: list[str], chunk_count: int) -> list[list[str]]:
    chunk_count = max(1, min(chunk_count, len(texts)))
    chunk_size = max(1, (len(texts) + chunk_count - 1) // chunk_count)
    return [texts[index : index + chunk_size] for index in range(0, len(texts), chunk_size)]


hybrid_executor = HybridCPUExecutor(process_threshold=10000, max_workers=2)
atexit.register(hybrid_executor.shutdown)
