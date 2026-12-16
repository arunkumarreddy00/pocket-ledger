"""JSON storage and CSV export for expense entries."""

import csv
import json
import os
import tempfile
from pathlib import Path
from typing import List

from expense_tracker.errors import ExpenseTrackerError
from expense_tracker.models import Expense


def load_expenses(path: Path) -> List[Expense]:
    """Read expenses from JSON, returning an empty list for a new ledger."""
    try:
        raw_data = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError) as exc:
        raise ExpenseTrackerError("could not read {}: {}".format(path, exc)) from exc

    try:
        data = json.loads(raw_data)
    except json.JSONDecodeError as exc:
        raise ExpenseTrackerError("expense data is not valid JSON: {}".format(path)) from exc
    if not isinstance(data, list):
        raise ExpenseTrackerError("expense data must contain a JSON list")
    return [Expense.from_dict(item) for item in data]


def save_expenses(path: Path, expenses: List[Expense]) -> None:
    """Write all expenses atomically so an interrupted save keeps old data."""
    temporary_path = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(
                [expense.to_dict() for expense in expenses],
                temporary_file,
                indent=2,
            )
            temporary_file.write("\n")
        os.replace(str(temporary_path), str(path))
    except OSError as exc:
        raise ExpenseTrackerError("could not save {}: {}".format(path, exc)) from exc
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def export_csv(path: Path, expenses: List[Expense]) -> None:
    """Export expenses to a spreadsheet-friendly CSV file."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(
                csv_file,
                fieldnames=["id", "date", "category", "description", "amount"],
            )
            writer.writeheader()
            for expense in expenses:
                writer.writerow(expense.to_dict())
    except OSError as exc:
        raise ExpenseTrackerError("could not export {}: {}".format(path, exc)) from exc
