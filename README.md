# Personal Budget Manager · Release 2

Python I · Practice 2

How much did I keep each month, and which expenses explain the difference?
The `analyze` command reads a transaction CSV, lists rejected rows, and builds
pandas reports from the valid transactions. Each currency has its own totals.

## Run the analysis

Use Python 3.12 and pandas 2.2.3. From the folder containing `budget.py`,
install the dependency in a Python environment with
`python -m pip install -r requirements.txt`. Run the following commands there.

```sh
python budget.py --file data/sample_transactions.csv analyze
python budget.py --file data/sample_transactions.csv analyze --month 2026-10
python budget.py --file data/sample_transactions.csv analyze --category food
python budget.py --file data/sample_transactions.csv analyze --month 2026-10 --category food
python budget.py --file data/sample_invalid_transactions.csv analyze
python budget.py --file data/sample_transactions.csv analyze --export reports
python -m unittest discover -s tests -v
```

On Windows with **uv**, use the commands below without activating a virtual
environment. The first run may download Python and pandas. To run any example
above, put `uv run --no-project --python 3.12 --with-requirements requirements.txt`
before `python`.

```powershell
uv run --no-project --python 3.12 --with-requirements requirements.txt python budget.py --file data/sample_transactions.csv analyze
uv run --no-project --python 3.12 --with-requirements requirements.txt python -m unittest discover -s tests -v
```

The global `--file` comes before the command. The default is
`data/transactions.csv`. Release 1 commands `add`, `list`, `summary`, `backup`
and `undo` remain available. Run `python budget.py --help` for details.

## What the examples show

The [valid sample](data/sample_transactions.csv) has 24 synthetic transactions.

| Currency | Transactions | Income | Expenses | Balance |
| --- | ---: | ---: | ---: | ---: |
| EUR | 13 | 4,150.00 | 2,200.00 | 1,950.00 |
| GBP | 2 | 100.00 | 0.00 | 100.00 |
| USD | 9 | 1,000.00 | 300.00 | 700.00 |

A filter displays the matching records and recalculates **all** reports on
that selection. The two filters together select October food expenses of
EUR 300.00 and USD 50.00. Each is 100% of the selected expenses in its currency.
With only October selected, food is EUR 300.00 out of EUR 1,200.00, or 25.00%.

The export command writes the [monthly summary](examples/monthly_summary.csv)
and [category ranking](examples/category_ranking.csv) into the chosen folder.
These links show the full-sample exports. Choose a fresh output folder for
a second run. The program refuses to replace either file. Append `--export DIR`
to a filtered analysis to export just that selection.

### Interpretation

- October EUR income rose by 150.00, but expenses rose by 200.00. The monthly
  surplus therefore fell by 50.00, from 1,000.00 in September to 950.00 in October.
- Housing accounted for 1,400.00 of the 2,200.00 EUR spent across both months
  (63.64%). Rent stayed at 700.00 a month. Food alone accounted for half of
  the October spending increase, rising from 200.00 to 300.00 EUR.

Two months of fictional transactions cannot establish a long-term spending
trend or predict a real household's future expenses.

## Rules and limitations

- Use a UTF-8 CSV with one header. Analysis accepts the six named columns
  in any order and ignores additional named columns. The ledger commands
  that edit data require the original six-column order.
- `id` uses uppercase T and at least three digits, with a positive numeric
  part. IDs are text. The program compares them after trimming whitespace.
  Every occurrence of a repeated ID is excluded before any filters are applied.
- `date` is a real calendar date in YYYY-MM-DD format. Months use YYYY-MM.
- `kind` determines the permitted `category`. Income accepts salary, freelance,
  gift or other. Expenses accept food, housing, transport, utilities, health,
  education, entertainment or other.
- `amount` is a positive finite decimal up to 1,000,000,000 with at most two
  digits after a decimal point. Use plain digits, without currency symbols,
  thousands separators or exponents. Money stays in `Decimal` from text to totals.
- `currency` accepts EUR, GBP or USD. There is no exchange-rate conversion.
  Surrounding spaces are trimmed. Kind, category and currency ignore case.
- The [invalid sample](data/sample_invalid_transactions.csv) has 12 rows.
  Ten are rejected, including both copies of T005. T001 and T004 leave EUR 85.00.
  Messages go to stderr and use CSV record numbers with the header counted as 1.
  Missing files, malformed quoting, bad headers, empty input and a file with no
  valid rows stop analysis. A filter with no matches displays a message.
- `share_pct` divides each category's spending by all selected expenses in the
  same currency, then multiplies by 100. Zero expenses produce an explicit
  `N/A` row. Each share is rounded separately, so the sum can differ slightly
  from 100%. Use `keep_default_na=False` when reloading literal `N/A` with pandas.
- The CSV fits in memory. This is a single-user application without file locking.

See [design decisions](DESIGN.md) and [AI disclosure](AI_DISCLOSURE.md).
The original notebook and Windows test transcript concern Release 1 only.

## Reviewed version

[Practice 2 commit dbfc3b5138732101a53afcf24ceead94646a42b5](https://github.com/leofedie/budget-manager/commit/dbfc3b5138732101a53afcf24ceead94646a42b5)
