"""Practice 2 checks with independent expected amounts, plus a real CLI export."""
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.budget_manager.analysis import (
    category_ranking, export_reports, load_for_analysis, select_transactions, totals,
)
from src.budget_manager.cli import main
from src.budget_manager.validation import make_transaction

DATA = Path(__file__).resolve().parents[1] / "data"
SAMPLE = DATA / "sample_transactions.csv"
INVALID = DATA / "sample_invalid_transactions.csv"
HEADER = "id,date,kind,category,amount,currency\n"


def run_cli(path, *options):
    output, errors = io.StringIO(), io.StringIO()
    with redirect_stdout(output), redirect_stderr(errors):
        status = main(["--file", str(path), "analyze", *options])
    return status, output.getvalue(), errors.getvalue()


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.path = self.directory / "ledger.csv"

    def test_overview_per_currency(self):
        frame, issues = load_for_analysis(SAMPLE)
        self.assertEqual(issues, [])
        self.assertEqual(len(frame), 24)
        report = totals(select_transactions(frame), ["currency"]).set_index("currency")
        self.assertEqual(list(report.index), ["EUR", "GBP", "USD"])
        self.assertEqual(report.loc["EUR"].tolist(), [
            13, Decimal("4150.00"), Decimal("2200.00"), Decimal("1950.00")])
        self.assertEqual(report.loc["USD"].tolist(), [
            9, Decimal("1000.00"), Decimal("300.00"), Decimal("700.00")])

    def test_same_month_different_years_and_exact_cents(self):
        self.path.write_text(HEADER +
            "T001,2025-09-10,expense,food,0.10,EUR\n"
            "T002,2025-09-11,expense,food,0.20,EUR\n"
            "T003,2026-09-10,income,salary,10,EUR\n", encoding="utf-8")
        frame, _ = load_for_analysis(self.path)
        self.assertIsInstance(frame.at[0, "amount"], Decimal)
        monthly = totals(select_transactions(frame), ["currency", "month"])
        self.assertEqual(list(monthly.month), ["2025-09", "2026-09"])
        self.assertEqual(list(monthly.balance), [Decimal("-0.30"), Decimal("10.00")])
        self.assertEqual(list(monthly.income), [Decimal("0.00"), Decimal("10.00")])
        self.assertIsInstance(make_transaction("T010", "2026-09-10", "expense",
                                               "food", "0.10", "EUR").amount, Decimal)

    def test_month_category_and_combined_filters(self):
        frame, _ = load_for_analysis(SAMPLE)
        self.assertEqual(len(select_transactions(frame, month="2026-09")), 11)
        self.assertEqual(len(select_transactions(frame, category="food")), 7)
        food = select_transactions(frame, month="2026-10", category=" FOOD ")
        self.assertEqual(list(food.id), ["T015", "T019", "T021"])
        ranking = category_ranking(food)
        self.assertEqual(list(ranking.expenses), [Decimal("300.00"), Decimal("50.00")])
        self.assertEqual(list(ranking.share_pct), [Decimal("100.00"), Decimal("100.00")])
        status, output, _ = run_cli(SAMPLE, "--month", "2026-10", "--category", "food")
        self.assertEqual(status, 0)
        self.assertIn("T015", output)
        self.assertNotIn("T003", output)
        self.assertIn("Selected transactions: 3", output)

    def test_ranking_uses_selected_currency_expenses(self):
        frame, _ = load_for_analysis(SAMPLE)
        ranking = category_ranking(select_transactions(frame, month="2026-10"))
        eur = ranking.loc[ranking.currency == "EUR"]
        self.assertEqual(list(eur.category), ["housing", "food", "utilities", "transport"])
        self.assertEqual(list(eur.share_pct), [
            Decimal("58.33"), Decimal("25.00"), Decimal("10.00"), Decimal("6.67")])
        usd = ranking.loc[ranking.currency == "USD"]
        self.assertEqual(usd.iloc[0].share_pct, Decimal("62.50"))

    def test_income_only_gives_na(self):
        frame, _ = load_for_analysis(SAMPLE)
        salary = select_transactions(frame, category="salary")
        self.assertEqual(category_ranking(salary).iloc[0].tolist(),
                         ["EUR", "N/A", Decimal("0.00"), "N/A"])
        status, output, _ = run_cli(SAMPLE, "--category", "salary")
        self.assertEqual(status, 0)
        self.assertIn("N/A", output)

    def test_invalid_rows_and_duplicates_before_filtering(self):
        before = INVALID.read_bytes()
        frame, issues = load_for_analysis(INVALID)
        self.assertEqual(list(frame.id), ["T001", "T004"])
        self.assertEqual(len(issues), 10)
        self.assertIn("Row 3: amount", issues[0])
        self.assertIn("Row 4: date", issues[1])
        self.assertIn("Row 6: duplicate id T005", issues[2])
        self.assertIn("Row 7: duplicate id T005", issues[3])
        self.assertIn("amount is missing", issues[5])
        status, output, errors = run_cli(INVALID, "--month", "2026-09")
        self.assertEqual(status, 0)
        self.assertIn("85.00", output)
        self.assertEqual(errors.count("duplicate id T005"), 2)
        self.assertEqual(INVALID.read_bytes(), before)

    def test_all_invalid_and_field_errors(self):
        self.path.write_text(HEADER +
            "wrong,2025-02-29,income,food,NaN,XYZ\n"
            "T002,,expense,,0,EUR\n"
            "T003,2025-01-01,transfer,other,1.005,EUR\n", encoding="utf-8")
        status, _, errors = run_cli(self.path, "--export", str(self.directory))
        self.assertEqual(status, 2)
        for reason in ["id must", "date must", "unknown income category", "amount",
                       "currency must", "kind must", "No valid transactions"]:
            self.assertIn(reason, errors)
        self.assertFalse((self.directory / "monthly_summary.csv").exists())

    def test_missing_file_empty_data_and_bad_headers(self):
        status, _, errors = run_cli(self.path)
        self.assertEqual(status, 1)
        self.assertIn("not found", errors)
        cases = [
            ("", "Empty dataset"), ("\n", "Empty dataset"), ("   ", "Empty dataset"),
            (HEADER, "Empty dataset"),
            ("id,kind,category,amount\n", "Missing columns: date, currency"),
            ("id,date,kind,category,amount\nT001,2026-02-01,expense,food,1,EUR\n",
             "Missing columns: currency"),
            (HEADER.strip() + ",amount\n", "Repeated column"),
            (HEADER + '"unclosed,', "Malformed CSV"),
        ]
        for contents, message in cases:
            with self.subTest(contents=contents):
                self.path.write_text(contents, encoding="utf-8")
                status, _, errors = run_cli(self.path)
                self.assertEqual(status, 2)
                self.assertIn(message, errors)

    def test_bad_width_rows_do_not_hide_good_rows(self):
        self.path.write_text(HEADER +
            "T001,2026-09-01,expense,food,1,EUR,extra\n"
            "T002,2026-09-02,income,gift,2\n"
            "T003,2026-09-03,expense,food,3,EUR\n", encoding="utf-8")
        frame, issues = load_for_analysis(self.path)
        self.assertEqual(list(frame.id), ["T003"])
        self.assertIn("Row 2: number of fields", issues[0])
        self.assertIn("Row 3: number of fields", issues[1])

    def test_reordered_columns_case_whitespace_and_duplicate_spaces(self):
        self.path.write_text("date,id,amount,kind,category,currency,note\n"
            "2024-02-29,T001, 18.50 , Expense , FOOD , eur ,ok\n"
            "2024-02-29,T002,10,expense,food,USD,dup\n"
            "2024-02-28, T002 ,20,expense,food,EUR,dup\n", encoding="utf-8-sig")
        frame, issues = load_for_analysis(self.path)
        self.assertEqual(len(issues), 2)
        self.assertEqual(frame.iloc[0].tolist(),
                         ["T001", "2024-02-29", "expense", "food", Decimal("18.50"), "EUR"])

    def test_bad_filters_and_no_matches(self):
        for options in [("--month", "2026-13"), ("--month", "2026-1"), ("--category", "xyz")]:
            self.assertEqual(run_cli(SAMPLE, *options)[0], 2)
        status, output, _ = run_cli(SAMPLE, "--month", "2001-01", "--export", str(self.directory))
        self.assertEqual(status, 0)
        self.assertIn("No transactions match", output)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_export_read_back_matches_hand_calculations(self):
        before = SAMPLE.read_bytes()
        status, _, errors = run_cli(SAMPLE, "--export", str(self.directory))
        self.assertEqual((status, errors), (0, ""))
        monthly = pd.read_csv(self.directory / "monthly_summary.csv", dtype=str)
        ranking = pd.read_csv(self.directory / "category_ranking.csv", dtype=str,
                              keep_default_na=False)
        self.assertEqual(monthly.columns.tolist(),
                         ["currency", "month", "transactions", "income", "expenses", "balance"])
        self.assertEqual(ranking.columns.tolist(), ["currency", "category", "expenses", "share_pct"])
        self.assertEqual(len(monthly), 6)
        self.assertEqual(monthly.iloc[1].tolist(), ["EUR", "2026-10", "7", "2150.00", "1200.00", "950.00"])
        self.assertEqual(ranking.iloc[0].tolist(), ["EUR", "housing", "1400.00", "63.64"])
        self.assertEqual(ranking.iloc[4].tolist(), ["GBP", "N/A", "0.00", "N/A"])
        self.assertEqual(ranking.iloc[5].tolist(), ["USD", "education", "125.00", "41.67"])
        self.assertEqual(SAMPLE.read_bytes(), before)

    def test_export_protects_source_and_existing_reports(self):
        for filename in ("monthly_summary.csv", "category_ranking.csv"):
            with self.subTest(filename=filename):
                source = self.directory / filename
                source.write_bytes(SAMPLE.read_bytes())
                status, _, errors = run_cli(source, "--export", str(self.directory))
                self.assertIn(status, (1, 2))
                self.assertIn(str(source), errors)
                self.assertEqual(source.read_bytes(), SAMPLE.read_bytes())
                self.assertEqual(list(self.directory.iterdir()), [source])
                source.unlink()
        existing = self.directory / "category_ranking.csv"
        existing.write_text("keep me", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            export_reports(SAMPLE, self.directory, pd.DataFrame(), pd.DataFrame())
        self.assertEqual(existing.read_text(encoding="utf-8"), "keep me")
        self.assertFalse((self.directory / "monthly_summary.csv").exists())


if __name__ == "__main__":
    unittest.main()
