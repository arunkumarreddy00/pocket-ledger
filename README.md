# Pocket Ledger

Pocket Ledger is a beginner-friendly command-line expense tracker. It saves
your entries locally, lets you review spending by month or category, and can
export a spreadsheet-friendly CSV report. It uses only Python's standard
library at runtime.

## Features

- Add, list, filter, and delete expenses
- Show monthly totals grouped by category
- Export all expenses or one month to CSV
- Keep data in a local JSON file with exact two-decimal amounts
- Choose a custom data file for backups or separate ledgers

## Requirements

- Python 3.8 or newer
- `pip`

## Setup

Create and activate a virtual environment from the project directory:

```shell
python -m venv .venv
```

On macOS or Linux:

```shell
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install Pocket Ledger and its test dependency:

```shell
python -m pip install -e ".[test]"
```

The test extra installs pytest. The `ledger` application itself uses only
Python's standard library.

## Quick start

Record a lunch expense:

```shell
ledger add --amount 12.50 --category Food --description "Lunch with a friend"
```

Show all saved expenses:

```shell
ledger list
```

Show spending for a month:

```shell
ledger summary --month 2026-12
```

By default, the JSON ledger is saved to `~/.pocket-ledger/expenses.json`
(under your home directory). To use another file, place the global
`--data-file` option before the subcommand:

```shell
ledger --data-file ./my-expenses.json add --amount 4.25 --category Travel --description "Bus fare"
```

## Commands

### Add an expense

```shell
ledger add --amount 12.50 --category Food --description "Lunch" --date 2026-12-16
```

`--date` is optional and defaults to today. Amounts must be positive and may
have at most two decimal places. Categories and descriptions cannot be empty.

### List and filter expenses

```shell
ledger list
ledger list --month 2026-12
ledger list --category Food
ledger list --month 2026-12 --category Food
```

### Summarize a month

```shell
ledger summary
ledger summary --month 2026-12
```

Without `--month`, the current month is used. Totals are grouped by category.

### Delete an expense

Use the ID shown in `ledger list`:

```shell
ledger delete abc123def456
```

### Export to CSV

```shell
ledger export --output reports/expenses.csv
ledger export --month 2026-12 --output december.csv
```

### Other options

```shell
ledger --help
ledger --version
```

## Tests

Run the focused test suite:

```shell
python -m pytest
```

Tests use a temporary data file so they do not read or change your real ledger.

## GitHub automations

- **CI** runs the test suite on pushes to `main`, pull requests, or manually.
  It checks Python 3.8, 3.11, and 3.14.
- **Releases** are built automatically when a version tag such as `v0.2.0` is
  pushed. The workflow attaches the source archive and wheel to a GitHub
  release. Update the version in `pyproject.toml` and
  `src/expense_tracker/__init__.py` before creating a release tag.
- **Dependabot** checks weekly for updates to Python packages and GitHub
  Actions.
