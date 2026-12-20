from dataclasses import dataclass
from dataclasses import field
from decimal import Decimal


@dataclass(frozen=True)
class Entry:
    payer: str
    amount: Decimal
    note: str = ""


@dataclass
class Ledger:
    entries: list[Entry] = field(default_factory=list)

    def add(self, payer: str, amount: str, note: str = "") -> Entry:
        entry = Entry(payer, Decimal(amount), note)
        self.entries.append(entry)
        return entry

    def balances(self) -> dict[str, Decimal]:
        if not self.entries:
            return {}
        share = sum(e.amount for e in self.entries) / len({e.payer for e in self.entries})
        paid: dict[str, Decimal] = {}
        for e in self.entries:
            paid[e.payer] = paid.get(e.payer, Decimal(0)) + e.amount
        return {payer: total - share for payer, total in paid.items()}
