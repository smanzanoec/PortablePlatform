"""Thread-safe log buffer that any number of WebSocket clients can follow.

Producers (logging handlers, the runner's output thread) call ``publish``.
Each consumer keeps its own cursor, so every connected client sees every
message instead of clients stealing chunks from one shared queue.
"""

import asyncio
import itertools
import logging
import threading
from collections import deque
from typing import AsyncIterator, Callable, List, Optional, Tuple

from fastapi import WebSocket, WebSocketDisconnect

LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"


class LogStream:
    def __init__(self, max_chunks: int = 5000):
        self._lock = threading.Lock()
        self._chunks: "deque[str]" = deque(maxlen=max_chunks)
        self._end = 0  # sequence number one past the newest chunk

    # File-like interface so a logging.StreamHandler can write straight into it.
    def write(self, text: str) -> None:
        self.publish(text)

    def flush(self) -> None:
        pass

    def handler(self) -> logging.Handler:
        h = logging.StreamHandler(self)
        h.setFormatter(logging.Formatter(LOG_FORMAT))
        return h

    def publish(self, text: str) -> None:
        if not text:
            return
        with self._lock:
            self._chunks.append(text)
            self._end += 1

    def clear(self) -> None:
        with self._lock:
            self._chunks.clear()

    @property
    def end(self) -> int:
        with self._lock:
            return self._end

    def read_from(self, cursor: int) -> Tuple[List[str], int]:
        """Return chunks published at or after ``cursor`` and the new cursor."""
        with self._lock:
            start = self._end - len(self._chunks)
            cursor = max(cursor, start)
            return list(itertools.islice(self._chunks, cursor - start, None)), self._end

    async def follow(
        self,
        *,
        replay: bool = False,
        until: Optional[Callable[[], bool]] = None,
        poll_interval: float = 0.1,
    ) -> AsyncIterator[str]:
        """Yield new output as it arrives.

        replay: start with everything still in the buffer.
        until:  stop once this returns True and all output has been sent.
        """
        cursor = 0 if replay else self.end
        while True:
            items, cursor = self.read_from(cursor)
            if items:
                yield "".join(items)
            elif until is not None and until() and cursor == self.end:
                return
            await asyncio.sleep(poll_interval)


async def stream_to_websocket(websocket: WebSocket, chunks: AsyncIterator[str]) -> None:
    """Send ``chunks`` to the client until either side finishes.

    A receive task runs alongside the sender, so a client that disconnects
    while the log is quiet is noticed straight away instead of leaving a
    polling loop running forever.
    """
    await websocket.accept()

    async def sender() -> None:
        async for chunk in chunks:
            await websocket.send_text(chunk)

    async def receiver() -> None:
        try:
            while True:
                message = await websocket.receive()
                if message["type"] == "websocket.disconnect":
                    return
        except (WebSocketDisconnect, RuntimeError):
            return

    send_task = asyncio.create_task(sender())
    recv_task = asyncio.create_task(receiver())
    done, pending = await asyncio.wait({send_task, recv_task}, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)

    if send_task in done and send_task.exception() is None:
        try:
            await websocket.close()
        except RuntimeError:
            pass
