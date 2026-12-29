import csv
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parent
MONTHS = [f"{year}-{month:02d}" for year in range(2023, 2026) for month in range(1, 13)]


def read_months(path, expected, column="month"):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            month = row[column].removesuffix("-01") if column == "event_month" else row[column]
            month = month or "Outside"
            if month in rows:
                raise ValueError(f"{path.name}: duplicate month {month}")
            rows[month] = row
    differences = set(expected) ^ set(rows)
    if differences:
        raise ValueError(f"{path.name}: unexpected or missing months {sorted(differences)}")
    return rows


def match(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual} != {expected}")


def verify():
    folder = ROOT / "evidence"
    sources = read_months(folder / "source_controls.csv", MONTHS)
    runs = read_months(folder / "manifest.csv", MONTHS)
    partitions = read_months(folder / "published.csv", MONTHS)
    match("Distinct runs", len({row["run_id"] for row in runs.values()}), len(MONTHS))
    match("Distinct files", len({row["sha256"] for row in sources.values()}), len(MONTHS))
    for month in MONTHS:
        source, run, fact = sources[month], runs[month], partitions[month]
        match(f"{month} SHA-256", run["sha256"], source["sha256"])
        match(f"{month} run", fact["run_id"], run["run_id"])
        match(
            f"{month} status",
            (run["status"], run["starts"], run["verified"]),
            ("Success", "7", "1"),
        )
        match(
            f"{month} controls",
            (fact["rules"], fact["tests"], fact["reconciled"], fact["missing_totals"]),
            ("10", "24", "t", "0"),
        )
        for count in (run["expected_rows"], fact["expected_rows"], fact["rows"]):
            match(f"{month} rows", count, source["rows"])
        for field, control in (
            ("gross", "gross_cents"),
            ("negatives", "negative_cents"),
            ("net", "net_cents"),
        ):
            match(f"{month} {field}", Decimal(fact[field]) * 100, int(source[control]))
        match(
            f"{month} balance",
            Decimal(fact["gross"]) + Decimal(fact["negatives"]),
            Decimal(fact["net"]),
        )

    periods = MONTHS + ["Outside"]
    events = read_months(folder / "event_months.csv", periods, "event_month")
    calendar = read_months(ROOT.parent / "powerbi" / "event_controls.csv", periods)
    for period in periods:
        event, control = events[period], calendar[period]
        match(f"{period} pickups", event["records"], control["pickups"])
        match(f"{period} passengers", event["reported_passengers"], control["passengers"])
        match(f"{period} coverage", event["known"], control["known"])
        match(f"{period} net", Decimal(event["signed_amount"]) * 100, int(control["net_cents"]))

    rows = sum(int(row["rows"]) for row in sources.values())
    cents = sum(int(row["net_cents"]) for row in sources.values())
    for endpoint in ("pickups", "dropoffs"):
        match(endpoint, sum(int(row[endpoint]) for row in calendar.values()), rows)
    match("Revenue", sum(int(row["net_cents"]) for row in calendar.values()), cents)
    outside = calendar["Outside"]
    report_rows = rows - int(outside["pickups"])
    report_net = Decimal(cents - int(outside["net_cents"])) / 100
    tests = sum(int(row["tests"]) for row in partitions.values())
    print(f"PASS | {len(MONTHS)} months | {rows:,} source rows | {tests} dbt results")
    print(
        f"PASS | {report_rows:,} pickups | {report_net:,.2f} USD | {outside['pickups']} pickups outside"
    )


if __name__ == "__main__":
    verify()
