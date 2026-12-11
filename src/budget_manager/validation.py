"""Shared rules for entering transactions, loading a ledger and analysing CSVs."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .models import Transaction

CATEGORIES = {
    "expense": ("food", "housing", "transport", "utilities", "health",
                "education", "entertainment", "other"),
    "income": ("salary", "freelance", "gift", "other"),
}
CURRENCIES = ("EUR", "USD", "GBP")
CENT = Decimal("0.01")


def validate_amount(raw):
    """Read the original text as decimal money, rejecting fractions of a cent."""
    text = str(raw).strip()
    if not text:
        raise ValueError("amount is missing.")
    try:
        number = Decimal(text)
    except InvalidOperation:
        raise ValueError("amount must be a number, e.g. 18.50.") from None
    if not number.is_finite() or number <= 0:
        raise ValueError("amount must be > 0 and finite.")
    if number > 1_000_000_000:
        raise ValueError("amount must not exceed 1000000000.")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2})?", text):
        raise ValueError("amount must use plain digits with at most two decimal places.")
    return number.quantize(CENT)


def validate_date(raw):
    value = str(raw).strip()
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError("date must be a valid YYYY-MM-DD date.") from None
    if parsed.isoformat() != value:
        raise ValueError("date must be in YYYY-MM-DD format.")
    return value


def validate_month(raw):
    value = str(raw).strip()
    try:
        validate_date(value + "-01")
    except ValueError:
        raise ValueError("month must be a valid year-month date (YYYY-MM).") from None
    return value


def validate_filter_category(raw):
    value = raw.strip().lower()
    if not any(value in choices for choices in CATEGORIES.values()):
        raise ValueError(f"unknown category '{value}'.")
    return value


def make_transaction(id, date, kind, category, amount, currency):
    """Collect field problems so a rejected row can be fixed in one pass."""
    id = str(id).strip()
    kind = str(kind).strip().lower()
    category = str(category).strip().lower()
    currency = str(currency).strip().upper()
    errors = []
    if not re.fullmatch(r"T[0-9]{3,}", id) or not id[1:].strip("0"):
        errors.append("id must be a positive transaction ID, e.g. T001.")
    try:
        date = validate_date(date)
    except ValueError as error:
        errors.append(str(error))
    if kind not in CATEGORIES:
        errors.append("kind must be expense or income.")
    elif category not in CATEGORIES[kind]:
        allowed = ", ".join(CATEGORIES[kind])
        errors.append(f"unknown {kind} category '{category}'; choose {allowed}.")
    try:
        amount = validate_amount(amount)
    except ValueError as error:
        errors.append(str(error))
    if currency not in CURRENCIES:
        errors.append("currency must be EUR, USD or GBP.")
    if errors:
        raise ValueError(" ".join(errors))
    return Transaction(id, date, kind, category, amount, currency)
