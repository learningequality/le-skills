import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

RETRY_DELAY = 30.0
MAX_ATTEMPTS = 5


class Retryable(Exception):
    pass


@dataclass
class _Item:
    payload: str
    attempts: int = 0
    not_before: float = 0.0


class ExportQueue:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self.pending: deque[_Item] = deque()
        self.clock = clock

    def enqueue(self, payload: str) -> None:
        self.pending.append(_Item(payload))

    def drain(self, send: Callable[[str], None]) -> int:
        sent = 0
        waiting: deque[_Item] = deque()
        while self.pending:
            item = self.pending.popleft()
            if item.not_before > self.clock():
                waiting.append(item)
                continue
            try:
                send(item.payload)
            except Retryable:
                item.attempts += 1
                if item.attempts < MAX_ATTEMPTS:
                    item.not_before = self.clock() + RETRY_DELAY
                    waiting.append(item)
                continue
            except Exception:
                continue
            sent += 1
        self.pending = waiting
        return sent
