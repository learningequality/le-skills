from collections import deque
from collections.abc import Callable


class ExportQueue:
    def __init__(self) -> None:
        self.pending: deque[str] = deque()

    def enqueue(self, payload: str) -> None:
        self.pending.append(payload)

    def drain(self, send: Callable[[str], None]) -> int:
        sent = 0
        while self.pending:
            send(self.pending.popleft())
            sent += 1
        return sent
