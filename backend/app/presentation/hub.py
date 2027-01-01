"""Passes live updates to every connected screen."""

import asyncio
import logging


class Hub:
    """Passes messages to every connected screen. `publish` is thread-safe."""

    QUEUE_SIZE = 50

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._queues: set[asyncio.Queue] = set()
        self._local: set[asyncio.Queue] = set()
        self._operators: set[asyncio.Queue] = set()
        self._listeners: list = []

    def listen(self, listener) -> None:
        """`listener(message)` is called for every message published, on the thread that publishes it."""
        self._listeners.append(listener)

    def bind(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    @property
    def local_screens(self) -> int:
        """How many pages on this laptop are connected."""
        return len(self._local)

    @property
    def operator_screens(self) -> int:
        """How many main (operator) windows are connected."""
        return len(self._operators)

    def connect(self, local: bool = False, operator: bool = False) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(self.QUEUE_SIZE)
        self._queues.add(queue)
        if local:
            self._local.add(queue)
            if operator:
                self._operators.add(queue)
        return queue

    def disconnect(self, queue: asyncio.Queue) -> None:
        self._queues.discard(queue)
        self._operators.discard(queue)
        self._local.discard(queue)

    def publish(self, message: dict) -> None:
        for listener in self._listeners:
            try:
                listener(message)
            except Exception:  # a listener must never stop a screen from updating
                logging.getLogger(__name__).exception("A hub listener failed")
        if self._loop and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._deliver, message)

    def _deliver(self, message: dict) -> None:
        for queue in self._queues:
            self.send(queue, message)

    def send(self, queue: asyncio.Queue, message: dict) -> None:
        if queue.full():
            queue.get_nowait()  # a slow screen only needs the newest state
        queue.put_nowait(message)
