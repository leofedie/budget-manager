"""A consistent record structure for all transactions."""
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Transaction:
    id: str
    date: str
    kind: str
    category: str
    amount: Decimal
    currency: str


FIELDS = ("id", "date", "kind", "category", "amount", "currency")
