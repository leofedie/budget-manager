# AI disclosure · Practice 2

## Scope and purpose

I used ChatGPT to generate code and tests for Release 2, focusing on pandas-based financial analysis, monetary precision using Decimal and data validation. The project builds on my Practice 1 submission and incorporates the feedback received on that release.

| Files | Assistance |
| --- | --- |
| `src/budget_manager/analysis.py` | Created CSV checks, row validation, filters, grouped totals, expense ranking and safe export. |
| `cli.py`, `models.py`, `validation.py`, `services.py`, `__init__.py` in that package | Added the analysis command, changed amounts to Decimal, shared validation rules and updated the release label. |
| `tests/test_analysis.py`, `tests/test_budget.py` | Generated analysis tests and adjusted earlier assertions for Decimal and the expanded sample. |
| `data/`, `examples/`, `requirements.txt`, `.gitignore` | Prepared synthetic data, generated the two reports by running the CLI, specified pandas and excluded local reports. |
| `README.md`, `DESIGN.md`, `AI_DISCLOSURE.md` | Drafted the instructions, interpretation, design rationale and disclosure. |


## Student verification

Personal contribution. I integrated Release 2 into my existing Git repository, reviewed the financial aggregation and validation logic, executed all 24 automated tests and verified the numerical results and boundary cases. I used a ChatGPT-generated verification script to run the tests and compare the exported CSV files with the reference examples. ChatGPT also assisted with explaining technical concepts.

### Check 1 · October EUR results

- Input — `data/sample_transactions.csv` with `--month 2026-10`.
- Expected — EUR 2,150.00 minus EUR 1,200.00 leaves EUR 950.00.
  Food is EUR 300.00 out of EUR 1,200.00, or 25.00%.
- Observed result and corrections — The EUR balance was 950.00 and food represented 25% of total EUR expenses. Both results matched my expectations and no correction was necessary.

### Check 2 · Invalid records

- Input — `data/sample_invalid_transactions.csv` without filters.
- Expected — reject 10 rows including both copies of T005. T001 and T004
  leave EUR 100.00 minus EUR 15.00, or EUR 85.00.
- Observed result and corrections — Both transactions with ID T005 were excluded because their identifiers were duplicated. Only two valid transactions remained, resulting in a balance of EUR 85.00. The result matched my expectations and no correction was necessary.

### How the analysis works

- Monthly grouping: we group transactions by year/month and currency, sum income and expenses. We do this separately for each group, then calculate the monthly balance by subtracting expenses from income.
- Expense shares: we divide each category's expenses by the total selected expenses(in the same currency) and multiply by 100. We display N/A to avoid division by zero if total expenses are zero.
- Invalid rows: invalid records are marked with the row number and recorded reason for rejection. Duplicate IDs are excluded from the analysis because we have no general way to resolve which one is correct. The origianl CSV is not change and only valid transactions are used.
