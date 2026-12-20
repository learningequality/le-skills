from tallybook.queue import RETRY_DELAY
from tallybook.queue import ExportQueue
from tallybook.queue import Retryable


def test_drain_sends_in_order():
    queue = ExportQueue()
    queue.enqueue("a")
    queue.enqueue("b")
    sent = []
    assert queue.drain(sent.append) == 2
    assert sent == ["a", "b"]


def test_a_retryable_failure_waits_the_delay_then_sends():
    now = [0.0]
    queue = ExportQueue(clock=lambda: now[0])
    queue.enqueue("a")
    calls = []

    def flaky(payload):
        calls.append(payload)
        if len(calls) == 1:
            raise Retryable()

    assert queue.drain(flaky) == 0
    now[0] = RETRY_DELAY - 1
    assert queue.drain(flaky) == 0
    now[0] = RETRY_DELAY
    assert queue.drain(flaky) == 1
    assert calls == ["a", "a"]
