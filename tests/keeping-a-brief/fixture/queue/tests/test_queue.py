from tallybook.queue import ExportQueue


def test_drain_sends_in_order():
    queue = ExportQueue()
    queue.enqueue("a")
    queue.enqueue("b")
    sent = []
    assert queue.drain(sent.append) == 2
    assert sent == ["a", "b"]
