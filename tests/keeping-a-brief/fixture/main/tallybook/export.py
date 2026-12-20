import json

from tallybook.ledger import Ledger


def to_payload(ledger: Ledger) -> str:
    return json.dumps(
        [{"payer": e.payer, "amount": str(e.amount), "note": e.note} for e in ledger.entries],
        sort_keys=True,
    )
