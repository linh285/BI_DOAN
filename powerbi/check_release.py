import argparse
import base64
import csv
import json
import re
import zlib
from collections import Counter, defaultdict
from decimal import Decimal
from zipfile import ZipFile

from model import periods, root


def require(value, expected, label):
    if value != expected:
        raise ValueError(f"{label} expected {expected}, found {value}")


def contents(table):
    expression = "\n".join(table["partitions"][0]["source"]["expression"])
    columns = [c["name"] for c in table["columns"]]
    for chunk in re.findall(r'Binary\.FromText\("([^"]+)"', expression):
        rows = json.loads(zlib.decompress(base64.b64decode(chunk), -15))
        for row in rows:
            yield dict(zip(columns, row, strict=True))


def inspect_report(archive):
    require(archive.testzip(), None, "ZIP integrity")
    layout = json.loads(archive.read("Report/Layout").decode("utf-16le"))
    pages = layout["sections"]
    require(len(pages), 5, "page count")
    require(json.loads(layout["config"]).get("activeSectionIndex", 0), 0, "opening page")
    visuals = Counter()
    defaults = {}
    fields = [
        ("Year", "Month", "Day", "Hành khách", "Doanh thu"),
        (
            "Scope",
            "Year",
            "Month",
            "Day",
            "Hour",
            "Company",
            "Borough",
            "Manhattan",
            "Queens",
            "Bronx",
            "Brooklyn",
            "Staten Island",
        ),
        ("Bản đồ đón", "Bản đồ trả", "TopN", "Lượt Top N", "Weekday", "Hour", "Month", "Borough", "Zone"),
        ("Party", "Rate", "Distance", "Method", "Borough", "Month", "Boa gốc", "Tốc độ mph"),
        ("Pair", "Thay đổi thu", "Thay đổi chuyến", "Đóng góp", "Nhận định", "Phần giảm", "Giảm"),
    ]
    for i, page in enumerate(pages, 1):
        bound = set()
        require(page["displayName"][:2], f"{i:02d}", "page order")
        for container in page["visualContainers"]:
            visual = json.loads(container["config"])["singleVisual"]
            visuals[visual["visualType"]] += 1
            if visual["visualType"] == "slicer":
                column = visual["projections"]["Values"][0]["queryRef"]
                for option in visual.get("objects", {}).get("general", []):
                    selection = option["properties"].get("filter")
                    if selection:
                        condition = selection["filter"]["Where"][0]["Condition"]
                        defaults[column] = [v[0]["Literal"]["Value"] for v in condition["In"]["Values"]]
            for group in visual["projections"].values():
                bound.update(p["queryRef"].split(".")[-1] for p in group)
        require(set(fields[i - 1]) - bound, set(), "page " + str(i) + " missing bindings")
    require(visuals["slicer"], 22, "slicers")
    require(sum(visuals.values()), 63, "native visuals")
    require(
        defaults,
        {
            "Companies.Scope": ["'2023–2025'"],
            "LimitN.TopN": ["10L"],
            "Comparison.Pair": ["'Tháng · 2025-05 → 2025-06'"],
        },
        "default selections",
    )
    return visuals


def verify():
    with ZipFile(root / "NYC_Taxi.pbix") as saved:
        require(saved.getinfo("DataModel").file_size > 0, True, "imported dataset")
        counts = inspect_report(saved)
    with ZipFile(root / "NYC.pbit") as template:
        require(inspect_report(template), counts, "visual inventory")
    verify_model()


def verify_model():
    with ZipFile(root / "NYC.pbit") as template:
        inspect_report(template)
        model = json.loads(template.read("DataModelSchema").decode("utf-16le"))["model"]
    tables = {t["name"]: t for t in model["tables"]}
    require(len(tables), 12, "model tables")
    require(sum(len(t["measures"]) for t in tables.values()), 74, "DAX measures")
    with (root / "event_controls.csv").open(encoding="utf-8", newline="") as stream:
        controls = {row["month"]: row for row in csv.DictReader(stream) if row["month"] != "Outside"}
    require(list(controls), periods, "calendar coverage")
    pickups = {month: int(r["pickups"]) for month, r in controls.items()}
    dropoffs = {month: int(r["dropoffs"]) for month, r in controls.items()}
    revenue = {month: Decimal(r["net_cents"]) / 100 for month, r in controls.items()}
    require(len(model["relationships"]), 4, "dispatch relationships")
    locations = {z["ZoneID"]: z for z in contents(tables["TaxiAreas"])}
    require(sum(bool(z["Outline"]) for z in locations.values()), 263, "zone polygons")
    mapped = Counter()
    jfk = Counter()
    brooklyn = 0
    solo = 0
    historical = defaultdict(Decimal)
    for name in ("CalendarTrips", "Companies", "Tariffs", "Flow"):
        pu, do = Counter(), Counter()
        amount = defaultdict(Decimal)
        for row in contents(tables[name]):
            month = row["Month"]
            if name == "Flow":
                zone = locations[row["ZoneID"]]
                if zone["Outline"]:
                    mapped[row["Endpoint"]] += int(row["N"])
                if zone["Zone"].startswith("132 "):
                    jfk[row["Endpoint"]] += int(row["N"])
            if name == "Tariffs":
                if row["Method"] == "Flex Fare" and row["Borough"] == "Brooklyn":
                    brooklyn += int(row["N"])
                if row["Party"] == "1 khách" and row["Rate"] == "1 · Chuẩn" and row["Idx"] == "3":
                    solo += int(row["N"])
            if month == "2018-05":
                require(name, "Companies", "history scope")
                historical[row["Company"]] += Decimal(row["Amount"])
            elif row.get("Endpoint") == "DO":
                do[month] += int(row["N"])
            else:
                pu[month] += int(row["N"])
                amount[month] += Decimal(row["Amount"])
        require(dict(pu), pickups, name + " pickups")
        require(dict(amount), revenue, name + " revenue")
        if name == "Flow":
            require(dict(do), dropoffs, name + " dropoffs")
    require(brooklyn, 1642822, "Brooklyn Flex Fare")
    require(solo, 41432669, "solo / standard / 1–3 miles")
    require(dict(mapped), {"PU": 127565943, "DO": 126955021}, "mapped events")
    require(dict(jfk), {"PU": 6044719, "DO": 1413841}, "JFK")
    require(historical["CMT"], Decimal("65590655.94"), "CMT")
    require(historical["VTS"], Decimal("89474132.25"), "VTS")
    calendar = list(contents(tables["CalendarTrips"]))
    require(len(calendar), 1096, "pickup days")
    require(len({row["DateKey"] for row in calendar}), 1096, "unique days")
    for month, expected in controls.items():
        days = [r for r in calendar if r["Month"] == month]
        require(sum(int(r["Pax"]) for r in days), int(expected["passengers"]), month + " passengers")
        require(sum(int(r["Known"]) for r in days), int(expected["known"]), month + " known")
    routes = Counter()
    for r in contents(tables["Routes"]):
        routes[r["Route"]] += int(r["N"])
    require(sum(routes.values()), 126771512, "trips with two mapped endpoints")
    require(routes.most_common(2), [("237 → 236", 840635), ("236 → 237", 722146)], "top routes")
    comparison = defaultdict(dict)
    for r in contents(tables["Comparison"]):
        comparison[r["Pair"]][r["Stage"]] = r
        days = [a for a in calendar if a["DateKey"].startswith(r["Period"])]
        for field in ("N", "Amount", "Fare", "Tip", "Other"):
            require(sum(Decimal(a[field]) for a in days), Decimal(r[field]), r["Period"] + " " + field)
    require(len(comparison), 62, "comparison intervals")
    for label, stages in comparison.items():
        before, after = stages["Trước"], stages["Sau"]
        n0, n1 = Decimal(before["N"]), Decimal(after["N"])
        revenue0, revenue1 = Decimal(before["Amount"]), Decimal(after["Amount"])
        quantity = (n1 - n0) * revenue0 / n0
        mix = sum(Decimal(after[k]) - Decimal(before[k]) * n1 / n0 for k in ["Fare", "Tip", "Other"])
        delta = revenue1 - revenue0
        require((quantity + mix).quantize(Decimal("0.01")), delta, label + " bridge")
        print(
            f"{label} | trips {n1-n0} | revenue {delta:.2f} | volume {quantity:.2f} | per trip {mix:.2f}"
        )
    print("PASS | 5 pages | 63 visuals | 12 tables | 74 measures")
    print(
        "PASS |",
        sum(pickups.values()),
        "pickups |",
        sum(dropoffs.values()),
        "dropoffs |",
        sum(revenue.values()),
        "USD",
    )
    print("PASS | 2018 CMT and VTS | 1,096 days | Top routes | 62 comparison pairs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pbix", action="store_true", help="Check a Desktop-saved NYC_Taxi.pbix as well")
    args = parser.parse_args()
    if args.pbix:
        verify()
    else:
        verify_model()
