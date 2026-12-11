"""Read-only reports. Invalid rows are reported and never written back to the ledger."""
import csv
from dataclasses import asdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd

from .models import FIELDS
from .validation import CENT, make_transaction, validate_filter_category, validate_month

ZERO = Decimal("0.00")


def read_rows(path):
    """Check the CSV structure before pandas can infer an index or rename columns."""
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file, strict=True)
            header = next(reader, [])
            if not any(name.strip() for name in header):
                raise ValueError("Empty dataset: expected a header on the first line.")
            missing = [field for field in FIELDS if field not in header]
            if missing:
                raise ValueError("Missing columns: " + ", ".join(missing))
            if len(set(header)) != len(header):
                raise ValueError("Repeated column name in CSV header.")

            # Reserve enough columns for a stray extra field, then flag that row.
            widths = [len(row) for row in reader]
            if not widths:
                raise ValueError("Empty dataset: the header has no transactions.")
            file.seek(0)
            width = max(len(header), max(widths))
            raw = pd.read_csv(file, header=None, names=range(width), engine="python",
                              dtype=str, keep_default_na=False, skip_blank_lines=False)
    except FileNotFoundError:
        raise FileNotFoundError(f"Transaction file not found: {path}") from None
    except (csv.Error, pd.errors.ParserError) as error:
        raise ValueError(f"Malformed CSV: {error}") from None

    rows = raw.iloc[1:, :len(header)].fillna("")
    rows.columns = header
    wrong_size = {i for i, size in enumerate(widths, start=1) if size != len(header)}
    return rows[list(FIELDS)], wrong_size


def load_for_analysis(path):
    """Return a valid DataFrame and rejected row messages, counting the header as 1."""
    rows, wrong_size = read_rows(path)
    # Check every ID before filtering. A second copy may be outside the requested month.
    ids = rows["id"].str.strip()
    duplicates = ids.ne("") & ids.duplicated(keep=False)
    accepted, issues = [], []
    for index, row in rows.iterrows():
        reasons = []
        if index in wrong_size:
            reasons.append("number of fields does not match the header.")
        if duplicates.at[index]:
            reasons.append(f"duplicate id {ids.at[index]} (all copies excluded).")
        try:
            transaction = make_transaction(**row)
        except ValueError as error:
            reasons.append(str(error))
        if reasons:
            issues.append(f"Row {index + 1}: " + " ".join(reasons))
        else:
            accepted.append(asdict(transaction))
    return pd.DataFrame(accepted, columns=FIELDS), issues


def select_transactions(frame, month=None, category=None):
    """ISO dates have a consistent seven-character year-month prefix."""
    selected = frame.copy()
    selected["month"] = selected["date"].str.slice(0, 7)
    if month is not None:
        selected = selected.loc[selected["month"] == validate_month(month)]
    if category is not None:
        selected = selected.loc[selected["category"] == validate_filter_category(category)]
    return selected


def totals(selected, keys):
    """Use the same arithmetic for each currency and for each currency-month."""
    amount = selected["amount"]
    split = selected.assign(
        income=amount.where(selected["kind"] == "income", ZERO),
        expenses=amount.where(selected["kind"] == "expense", ZERO),
    )
    result = split.groupby(keys, as_index=False).agg(
        transactions=("id", "size"),
        income=("income", "sum"),
        expenses=("expenses", "sum"),
    )
    result["balance"] = result["income"] - result["expenses"]
    return result


def category_ranking(selected):
    """Rank only spending. Keep an explicit N/A row for currencies with no expenses."""
    expenses = selected.loc[selected["kind"] == "expense"]
    ranking = expenses.groupby(["currency", "category"], as_index=False).agg(
        expenses=("amount", "sum")
    )
    currencies = selected[["currency"]].drop_duplicates()
    ranking = currencies.merge(ranking, on="currency", how="left")
    ranking["category"] = ranking["category"].fillna("N/A")
    ranking["expenses"] = ranking["expenses"].fillna(ZERO)
    denominator = ranking.groupby("currency")["expenses"].transform("sum")
    ranking["share_pct"] = [
        (amount * 100 / total).quantize(CENT, rounding=ROUND_HALF_UP) if total else "N/A"
        for amount, total in zip(ranking["expenses"], denominator)
    ]
    return ranking.sort_values(["currency", "expenses", "category"],
                               ascending=[True, False, True], ignore_index=True)


def export_reports(source, directory, monthly, ranking):
    """Check both paths up front, then create files exclusively to protect existing data."""
    folder = Path(directory)
    paths = (folder / "monthly_summary.csv", folder / "category_ranking.csv")
    for path in paths:
        if path.resolve() == Path(source).resolve():
            raise ValueError(f"Refusing to overwrite the transaction file: {path}")
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"{path} already exists. Choose a new export directory.")
    folder.mkdir(parents=True, exist_ok=True)
    for path, report in zip(paths, (monthly, ranking)):
        report.to_csv(path, index=False, mode="x", encoding="utf-8", lineterminator="\n")
    return paths
