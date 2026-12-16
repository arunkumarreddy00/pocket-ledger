"""Command-line interface for Pocket Ledger."""

import argparse
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import List, Optional

from expense_tracker import __version__
from expense_tracker.errors import ExpenseTrackerError
from expense_tracker.models import Expense, parse_amount, parse_date, parse_month
from expense_tracker.storage import export_csv, load_expenses, save_expenses


def default_data_file() -> Path:
    """Return the user's default local ledger path."""
    return Path.home() / ".pocket-ledger" / "expenses.json"


def build_parser() -> argparse.ArgumentParser:
    """Build the command parser and its subcommands."""
    parser = argparse.ArgumentParser(
        prog="ledger",
        description="Track personal expenses in a local JSON file.",
    )
    parser.add_argument("--version", action="version", version="ledger {}".format(__version__))
    parser.add_argument(
        "--data-file",
        type=Path,
        default=default_data_file(),
        help="ledger JSON path (default: %(default)s)",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="record a new expense")
    add_parser.add_argument("--amount", required=True, type=parse_amount, help="amount, e.g. 12.50")
    add_parser.add_argument("--category", required=True, help="category, e.g. Food")
    add_parser.add_argument("--description", required=True, help="short note about the expense")
    add_parser.add_argument(
        "--date",
        default=date.today().isoformat(),
        type=parse_date,
        help="date in YYYY-MM-DD format (default: today)",
    )

    list_parser = commands.add_parser("list", help="show saved expenses")
    list_parser.add_argument("--month", type=parse_month, help="filter by month, e.g. 2026-12")
    list_parser.add_argument("--category", help="filter by category")

    delete_parser = commands.add_parser("delete", help="remove an expense by ID")
    delete_parser.add_argument("id", help="ID shown by the list command")

    summary_parser = commands.add_parser("summary", help="summarize spending by category")
    summary_parser.add_argument(
        "--month",
        type=parse_month,
        default=date.today().strftime("%Y-%m"),
        help="month in YYYY-MM format (default: current month)",
    )

    export_parser = commands.add_parser("export", help="export expenses to CSV")
    export_parser.add_argument("--output", required=True, type=Path, help="destination CSV file")
    export_parser.add_argument("--month", type=parse_month, help="export only this month")
    return parser


def _filtered_expenses(args: argparse.Namespace) -> List[Expense]:
    expenses = load_expenses(args.data_file)
    month = getattr(args, "month", None)
    category = getattr(args, "category", None)
    if month:
        expenses = [expense for expense in expenses if expense.date.startswith(month)]
    if category:
        expenses = [
            expense
            for expense in expenses
            if expense.category.casefold() == category.casefold()
        ]
    return sorted(expenses, key=lambda expense: (expense.date, expense.id), reverse=True)


def _print_expenses(expenses: List[Expense]) -> None:
    if not expenses:
        print("No expenses found.")
        return
    print("{:<12} {:<10} {:>10}  {:<16} {}".format("ID", "DATE", "AMOUNT", "CATEGORY", "DESCRIPTION"))
    print("-" * 75)
    for expense in expenses:
        print(
            "{:<12} {:<10} {:>10}  {:<16} {}".format(
                expense.id,
                expense.date,
                format(expense.amount, ".2f"),
                expense.category[:16],
                expense.description,
            )
        )


def _print_summary(expenses: List[Expense], month: str) -> None:
    totals = defaultdict(lambda: Decimal("0.00"))
    for expense in expenses:
        totals[expense.category] += expense.amount
    if not totals:
        print("No expenses found for {}.".format(month))
        return
    print("Spending summary for {}".format(month))
    print("-" * 32)
    for category in sorted(totals, key=str.casefold):
        print("{:<20} {:>10}".format(category, format(totals[category], ".2f")))
    print("-" * 32)
    print("{:<20} {:>10}".format("TOTAL", format(sum(totals.values()), ".2f")))


def main(argv: Optional[List[str]] = None) -> None:
    """Run one Pocket Ledger command."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "add":
            expense = Expense.create(
                args.amount,
                args.category,
                args.description,
                args.date,
            )
            expenses = load_expenses(args.data_file)
            expenses.append(expense)
            save_expenses(args.data_file, expenses)
            print("Added expense {}: {} ({}, {})".format(
                expense.id, format(expense.amount, ".2f"), expense.category, expense.date
            ))
        elif args.command == "list":
            _print_expenses(_filtered_expenses(args))
        elif args.command == "delete":
            expenses = load_expenses(args.data_file)
            remaining = [expense for expense in expenses if expense.id != args.id]
            if len(remaining) == len(expenses):
                parser.error("no expense found with ID {}".format(args.id))
            save_expenses(args.data_file, remaining)
            print("Deleted expense {}.".format(args.id))
        elif args.command == "summary":
            _print_summary(_filtered_expenses(args), args.month)
        elif args.command == "export":
            expenses = _filtered_expenses(args)
            export_csv(args.output, expenses)
            print("Exported {} expense(s) to {}.".format(len(expenses), args.output))
    except ExpenseTrackerError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
