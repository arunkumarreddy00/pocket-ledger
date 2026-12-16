import csv
import json

import pytest

from expense_tracker.cli import main
from expense_tracker.errors import ExpenseTrackerError
from expense_tracker.models import parse_amount, parse_date
from expense_tracker.storage import load_expenses


def run_cli(tmp_path, capsys, *args):
    data_file = tmp_path / "expenses.json"
    main(["--data-file", str(data_file), *args])
    return capsys.readouterr()


def test_add_and_list_expenses(tmp_path, capsys):
    added = run_cli(
        tmp_path,
        capsys,
        "add",
        "--amount",
        "12.50",
        "--category",
        "Food",
        "--description",
        "Lunch",
        "--date",
        "2026-12-10",
    )
    assert "Added expense" in added.out
    listed = run_cli(tmp_path, capsys, "list")
    assert "12.50" in listed.out
    assert "Food" in listed.out
    assert "Lunch" in listed.out


def test_list_filters_by_month_and_category(tmp_path, capsys):
    for amount, category, expense_date in (
        ("12.50", "Food", "2026-12-10"),
        ("8.00", "Transport", "2026-12-11"),
        ("30.00", "Food", "2026-11-10"),
    ):
        run_cli(
            tmp_path,
            capsys,
            "add",
            "--amount",
            amount,
            "--category",
            category,
            "--description",
            "Purchase",
            "--date",
            expense_date,
        )
    result = run_cli(tmp_path, capsys, "list", "--month", "2026-12", "--category", "food")
    assert "12.50" in result.out
    assert "8.00" not in result.out
    assert "30.00" not in result.out


def test_summary_totals_by_category(tmp_path, capsys):
    for amount in ("10.00", "2.50"):
        run_cli(tmp_path, capsys, "add", "--amount", amount, "--category", "Food",
                "--description", "Meal", "--date", "2026-12-01")
    result = run_cli(tmp_path, capsys, "summary", "--month", "2026-12")
    assert "12.50" in result.out
    assert "Food" in result.out


def test_delete_removes_an_expense(tmp_path, capsys):
    added = run_cli(tmp_path, capsys, "add", "--amount", "4.00", "--category", "Travel",
                    "--description", "Bus fare", "--date", "2026-12-01")
    expense_id = added.out.split()[2].rstrip(":")
    deleted = run_cli(tmp_path, capsys, "delete", expense_id)
    assert "Deleted expense" in deleted.out
    assert load_expenses(tmp_path / "expenses.json") == []


def test_export_writes_csv(tmp_path, capsys):
    run_cli(tmp_path, capsys, "add", "--amount", "7.25", "--category", "Books",
            "--description", "Notebook", "--date", "2026-12-01")
    output = tmp_path / "reports" / "expenses.csv"
    run_cli(tmp_path, capsys, "export", "--output", str(output))
    with output.open(encoding="utf-8", newline="") as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert len(rows) == 1
    assert rows[0]["amount"] == "7.25"
    assert rows[0]["description"] == "Notebook"


@pytest.mark.parametrize("value", ["0", "-1", "1.999", "abc", "NaN", "9" * 1000])
def test_amount_must_be_positive_and_have_at_most_two_decimals(value):
    with pytest.raises(ValueError):
        parse_amount(value)


def test_date_must_be_valid_iso_date():
    with pytest.raises(ValueError):
        parse_date("2026-02-30")


def test_corrupt_json_is_reported(tmp_path):
    data_file = tmp_path / "expenses.json"
    data_file.write_text("{", encoding="utf-8")
    with pytest.raises(ExpenseTrackerError, match="valid JSON"):
        load_expenses(data_file)


def test_non_utf8_data_is_reported(tmp_path):
    data_file = tmp_path / "expenses.json"
    data_file.write_bytes(b"\xff")
    with pytest.raises(ExpenseTrackerError, match="could not read"):
        load_expenses(data_file)


def test_saved_amount_is_stored_as_exact_decimal_text(tmp_path, capsys):
    run_cli(tmp_path, capsys, "add", "--amount", "0.10", "--category", "Food",
            "--description", "Snack", "--date", "2026-12-01")
    data = json.loads((tmp_path / "expenses.json").read_text(encoding="utf-8"))
    assert data[0]["amount"] == "0.10"
