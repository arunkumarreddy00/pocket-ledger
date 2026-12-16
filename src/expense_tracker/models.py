"""Expense data and input validation."""

import re
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict

from expense_tracker.errors import ExpenseTrackerError

CENT = Decimal("0.01")


def parse_amount(value: str) -> Decimal:
    """Parse a positive amount with at most two decimal places."""
    try:
        amount = Decimal(value)
        if not amount.is_finite() or amount <= 0:
            raise ValueError("amount must be greater than zero")
        if amount != amount.quantize(CENT):
            raise ValueError("amount may have at most two decimal places")
    except InvalidOperation:
        raise ValueError("amount must be a number with at most two decimal places")
    return amount


def parse_date(value: str) -> str:
    """Validate a date written as YYYY-MM-DD and return it unchanged."""
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise ValueError("date must use YYYY-MM-DD format")
    if parsed.isoformat() != value:
        raise ValueError("date must use YYYY-MM-DD format")
    return value


def parse_month(value: str) -> str:
    """Validate a month written as YYYY-MM."""
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise ValueError("month must use YYYY-MM format")
    return value


@dataclass(frozen=True)
class Expense:
    """One expense entry."""

    id: str
    amount: Decimal
    category: str
    description: str
    date: str

    def to_dict(self) -> Dict[str, str]:
        """Return a JSON-serializable representation."""
        return {
            "id": self.id,
            "amount": format(self.amount, ".2f"),
            "category": self.category,
            "description": self.description,
            "date": self.date,
        }

    @classmethod
    def create(
        cls, amount: Decimal, category: str, description: str, expense_date: str
    ) -> "Expense":
        """Create a new validated expense with a unique identifier."""
        category = category.strip()
        description = description.strip()
        if not category:
            raise ValueError("category cannot be empty")
        if not description:
            raise ValueError("description cannot be empty")
        return cls(
            id=uuid.uuid4().hex[:12],
            amount=amount,
            category=category,
            description=description,
            date=parse_date(expense_date),
        )

    @classmethod
    def from_dict(cls, data: Any) -> "Expense":
        """Load and validate one saved entry."""
        if not isinstance(data, dict):
            raise ExpenseTrackerError("an expense entry is not an object")
        try:
            expense_id = data["id"]
            category = data["category"].strip()
            description = data["description"].strip()
            amount = parse_amount(str(data["amount"]))
            expense_date = parse_date(data["date"])
        except (KeyError, AttributeError, TypeError, ValueError) as exc:
            raise ExpenseTrackerError("an expense entry has invalid fields") from exc
        if not isinstance(expense_id, str) or not expense_id.strip():
            raise ExpenseTrackerError("an expense entry has an invalid ID")
        if not category or not description:
            raise ExpenseTrackerError("an expense entry has an empty category or description")
        return cls(
            id=expense_id,
            amount=amount,
            category=category,
            description=description,
            date=expense_date,
        )
