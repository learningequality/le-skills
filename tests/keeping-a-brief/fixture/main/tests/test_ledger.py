from decimal import Decimal

from tallybook.export import to_payload
from tallybook.ledger import Ledger


def test_balances_split_evenly():
    ledger = Ledger()
    ledger.add("ana", "30")
    ledger.add("ben", "10")
    assert ledger.balances() == {"ana": Decimal(10), "ben": Decimal(-10)}


def test_payload_is_stable():
    ledger = Ledger()
    ledger.add("ana", "5", "coffee")
    assert to_payload(ledger) == '[{"amount": "5", "note": "coffee", "payer": "ana"}]'
