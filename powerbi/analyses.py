from decimal import Decimal
from model import account, integer, link, pcent, periods, records, table
from graphics import zone_path, region_image


def chosen(name):
    for row in records(name):
        if row["month"][:7] in periods:
            yield row


def companies():
    provider_names = {"": "Thiếu mã", "1": "CMT", "2": "Mã 2", "4": "Mã 4", "6": "Mã 6", "7": "Mã 7"}
    rows = []
    for source, months, scope in [
        ("History", ["2018-05"], "05/2018"),
        ("Provider", periods, "2023–2025"),
    ]:
        for row in records(source):
            month = row["day"][:7]
            if month not in months:
                continue
            names = provider_names.copy()
            if source == "History":
                names["2"] = "VTS"
            elif row["valid_from"].startswith("2025"):
                names.update({"2": "Curb", "6": "Myle", "7": "Helix"})
            rows.append(
                [
                    scope,
                    month[:4],
                    month,
                    row["day"][8:],
                    row["hour"].zfill(2),
                    row["borough"],
                    names[row["provider"]],
                    row["trips"],
                    row["net"],
                ]
            )
    measures = {
        "Chuyến theo hãng": ("SUM('Companies'[N])", integer),
        "Thu theo hãng": ("SUM('Companies'[Amount])", account),
        "USD theo hãng": ("DIVIDE(CONVERT([Thu theo hãng],DOUBLE),[Chuyến theo hãng])", account),
        "Tỷ lệ doanh thu": (
            "DIVIDE(CONVERT([Thu theo hãng],DOUBLE),CALCULATE([Thu theo hãng],ALLSELECTED('Companies'[Company])))",
            pcent,
        ),
    }
    for place in ["Manhattan", "Queens", "Brooklyn", "Bronx", "Staten Island"]:
        measures[place] = (
            f"""CALCULATE([Thu theo hãng],KEEPFILTERS('Companies'[Borough]="{place}"))""",
            account,
        )
    table(
        "Companies",
        dict(
            Scope="s", Year="s", Month="s", Day="s", Hour="s", Borough="s", Company="s", N="i", Amount="m"
        ),
        rows,
        measures,
    )


def riders():
    payment_names = {
        "": "Thiếu mã",
        "0": "Flex Fare",
        "1": "Thẻ",
        "2": "Tiền mặt",
        "3": "Miễn phí",
        "4": "Tranh chấp",
        "5": "Chưa rõ",
        "6": "Hủy",
    }
    rates = {
        "": "Thiếu mã",
        "1": "1 · Chuẩn",
        "2": "2 · JFK",
        "3": "3 · Newark",
        "4": "4 · Ngoại ô",
        "5": "5 · Thỏa thuận",
        "6": "6 · Đi nhóm",
        "99": "99 · Chưa rõ",
    }
    bands = ["Thiếu", "0", "0 < d < 1", "1 – <3", "3 – <5", "5 – <10", "10 – <20", "20 trở lên"]
    party = {
        "Solo": "1 khách",
        "2-4": "2–4 khách",
        "5+": "5+ khách",
        "Unknown": "Chưa biết",
        "Reported zero": "Khai báo 0",
    }
    rows = []
    for r in chosen("Fare"):
        rows.append(
            [
                r["month"][:7],
                r["borough"],
                payment_names[r["method"]],
                party[r["party"]],
                rates[r["rate"]],
                bands[int(r["band"])],
                r["band"],
                *[r[k] for k in "trips moving speeds cards ratios stable filtered net".split()],
            ]
        )
    table(
        "Tariffs",
        dict(
            Month="s",
            Borough="s",
            Method="s",
            Party="s",
            Rate="s",
            Distance="s",
            Idx="i",
            N="i",
            Moving="i",
            Speeds="d",
            Cards="i",
            Ratios="d",
            Stable="i",
            Filtered="d",
            Amount="m",
        ),
        rows,
        {
            "Lượt đi": ("SUM('Tariffs'[N])", integer),
            "Mẫu tốc độ": ("SUM('Tariffs'[Moving])", integer),
            "Mẫu boa": ("SUM('Tariffs'[Cards])", integer),
            "Tốc độ mph": ("DIVIDE(SUM('Tariffs'[Speeds]),[Mẫu tốc độ])", account),
            "Boa gốc": ("DIVIDE(SUM('Tariffs'[Ratios]),[Mẫu boa])", pcent),
            "Boa từ 1 USD": ("DIVIDE(SUM('Tariffs'[Filtered]),SUM('Tariffs'[Stable]))", pcent),
            "Tỷ trọng": ("DIVIDE([Lượt đi],CALCULATE([Lượt đi],ALLSELECTED('Tariffs'[Method])))", pcent),
            "Số tiền nhóm": ("SUM('Tariffs'[Amount])", account),
            "USD theo nhóm": ("DIVIDE(CONVERT(SUM('Tariffs'[Amount]),DOUBLE),[Lượt đi])", account),
        },
        {"Distance": "Idx"},
    )


def dispatch():
    zones = {r["zone_sk"]: r for r in records("Zone")}

    def label(z):
        return (
            z["location_id"]
            + "  "
            + ({"264": "Không rõ", "265": "Ngoài NYC"}.get(z["location_id"], z["zone_name"]))
        )

    places = [[z["zone_sk"], z["borough"], label(z), zone_path(z)] for z in zones.values()]
    table("TaxiAreas", dict(ZoneID="i", Borough="s", Zone="s", Outline="s"), places, {})
    table("ServiceMonths", dict(Month="s"), [[m] for m in periods], {})

    def flows():
        weekdays = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
        for r in chosen("Activity"):
            yield [
                r["month"][:7],
                r["zone_sk"],
                r["hour"].zfill(2),
                weekdays[int(r["dow"]) - 1],
                r["dow"],
                r["role"],
                r["trips"],
                r["net"],
            ]

    table(
        "Flow",
        dict(Month="s", ZoneID="i", Hour="s", Weekday="s", DayOrder="i", Endpoint="s", N="i", Amount="m"),
        flows(),
        {
            "Lượt đón": ("""CALCULATE(SUM('Flow'[N]),'Flow'[Endpoint]="PU")""", integer),
            "Lượt trả": ("""CALCULATE(SUM('Flow'[N]),'Flow'[Endpoint]="DO")""", integer),
            "Chênh lượt": ("[Lượt đón]-[Lượt trả]", integer),
            "Bản đồ đón": region_image("Lượt đón"),
            "Bản đồ trả": region_image("Lượt trả"),
        },
        {"Weekday": "DayOrder"},
    )

    def routes():
        for r in chosen("Routes"):
            origin = zones[r["origin"]]
            destination = zones[r["destination"]]
            if origin["zone_kind"] != "regular" or destination["zone_kind"] != "regular":
                continue
            route = origin["location_id"] + " → " + destination["location_id"]
            kind = "Nội vùng" if origin["zone_sk"] == destination["zone_sk"] else "Liên vùng"
            yield [
                r["month"][:7],
                origin["zone_sk"],
                destination["borough"],
                label(origin),
                label(destination),
                route,
                kind,
                r["trips"],
                r["net"],
            ]

    table("LimitN", dict(TopN="i"), [[n] for n in (5, 10, 15, 20, 50)], {})
    table(
        "Routes",
        dict(
            Month="s",
            ZoneID="i",
            ToBoro="s",
            Origin="s",
            Destination="s",
            Route="s",
            Kind="s",
            N="i",
            Amount="m",
        ),
        routes(),
        {
            "Số lượt tuyến": ("SUM('Routes'[N])", integer),
            "Lượt Top N": (
                """VAR limitRows = SELECTEDVALUE('LimitN'[TopN],10)
VAR best = TOPN(limitRows, ALLSELECTED('Routes'[Route],'Routes'[Origin],'Routes'[Destination]),[Số lượt tuyến],DESC,'Routes'[Route],ASC)
RETURN IF(CONTAINS(best,'Routes'[Route],SELECTEDVALUE('Routes'[Route])), [Số lượt tuyến])""".replace(
                    "\n", " "
                ),
                integer,
            ),
            "Tiền Top N": ("IF(NOT ISBLANK([Lượt Top N]),SUM('Routes'[Amount]))", account),
        },
    )

    for fact in ["Flow", "Routes"]:
        link(fact, "Month", "ServiceMonths", "Month")
        link(fact, "ZoneID", "TaxiAreas", "ZoneID")


def comparison_periods():
    for start, end in zip(periods, periods[1:]):
        yield f"Tháng · {start} → {end}", start, end
    for start, end in zip(periods, periods[12:]):
        yield f"Cùng kỳ · {start} → {end}", start, end
    for year in (2023, 2024):
        yield f"Năm · {year} → {year + 1}", str(year), str(year + 1)
    yield "Ngày · 11 → 18/01/2023", "2023-01-11", "2023-01-18"


def comparison():
    daily = [row for row in records("Calendar") if row["day"][:7] in periods]
    rows = []
    for title, before, after in comparison_periods():
        for i, date in enumerate([before, after]):
            selected = [r for r in daily if r["day"].startswith(date)]
            if not selected:
                raise ValueError(f"Missing period {date}")
            sums = [
                sum(Decimal(r[k]) for r in selected)
                for k in ["trips", "net", "fare", "tip", "other", "miles", "moving"]
            ]
            rows.append([title, date, "Trước" if i == 0 else "Sau", len(selected), *sums])
    message = """
    VAR volume = [Tác động sản lượng]
    VAR unitChange = [Mức thu mới] - [Mức thu gốc]
    VAR driver = IF(ABS(volume) >= ABS([Tác động mức thu]), "số chuyến", "mức thu mỗi lượt")
    RETURN "Doanh thu " & FORMAT([Thay đổi thu],"+0.00%;-0.00%;0%","vi-VN")
        & ", chủ yếu do " & driver & ". Số chuyến "
        & FORMAT([Thay đổi chuyến],"+0.00%;-0.00%;0%","vi-VN")
        & ", mức thu " & FORMAT(unitChange,"+0.000;-0.000;0","vi-VN") & " USD/lượt."
    """
    table(
        "Comparison",
        dict(
            Pair="s",
            Period="s",
            Stage="s",
            Days="i",
            N="i",
            Amount="m",
            Fare="m",
            Tip="m",
            Other="m",
            Miles="d",
            Moving="i",
        ),
        rows,
        {
            "Chuyến kỳ": ("SUM('Comparison'[N])", integer),
            "Tổng kỳ": ("SUM('Comparison'[Amount])", account),
            "USD / lượt": ("DIVIDE(CONVERT([Tổng kỳ],DOUBLE),[Chuyến kỳ])", account),
            "USD / ngày": ("DIVIDE(CONVERT([Tổng kỳ],DOUBLE),SUM('Comparison'[Days]))", account),
            "Cước bình quân": ("DIVIDE(CONVERT(SUM('Comparison'[Fare]),DOUBLE),[Chuyến kỳ])", account),
            "Boa bình quân": ("DIVIDE(CONVERT(SUM('Comparison'[Tip]),DOUBLE),[Chuyến kỳ])", account),
            "Còn lại": ("DIVIDE(CONVERT(SUM('Comparison'[Other]),DOUBLE),[Chuyến kỳ])", account),
            "Dặm hợp lệ": ("DIVIDE(SUM('Comparison'[Miles]),SUM('Comparison'[Moving]))", account),
            "Số ngày": ("SUM('Comparison'[Days])", integer),
            "Chuyến gốc": (
                """CALCULATE([Chuyến kỳ],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Trước")""",
                integer,
            ),
            "Chuyến mới": (
                """CALCULATE([Chuyến kỳ],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Sau")""",
                integer,
            ),
            "Thu gốc": (
                """CALCULATE([Tổng kỳ],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Trước")""",
                account,
            ),
            "Thu mới": (
                """CALCULATE([Tổng kỳ],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Sau")""",
                account,
            ),
            "Chênh thu": ("[Thu mới]-[Thu gốc]", account),
            "Chênh chuyến": ("[Chuyến mới]-[Chuyến gốc]", integer),
            "Thay đổi chuyến": ("DIVIDE([Chênh chuyến],[Chuyến gốc])", pcent),
            "Thay đổi thu": ("DIVIDE([Chênh thu],[Thu gốc])", pcent),
            "Mức thu gốc": ("DIVIDE(CONVERT([Thu gốc],DOUBLE),[Chuyến gốc])", account),
            "Mức thu mới": ("DIVIDE(CONVERT([Thu mới],DOUBLE),[Chuyến mới])", account),
            "Biến động đơn giá": ("DIVIDE([Mức thu mới]-[Mức thu gốc],[Mức thu gốc])", pcent),
            "Tác động sản lượng": ("[Chênh chuyến]*[Mức thu gốc]", account),
            "Tác động mức thu": ("[Chênh thu]-[Tác động sản lượng]", account),
            "Tác động số ngày": (
                """VAR baseDays=CALCULATE([Số ngày],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Trước") VAR lastDays=CALCULATE([Số ngày],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Sau") RETURN (lastDays-baseDays)*DIVIDE(CONVERT([Thu gốc],DOUBLE),baseDays)""",
                account,
            ),
            "Nhận định": (" ".join(message.split()), "@"),
            "Tác động thu ngày": ("[Chênh thu]-[Tác động số ngày]", account),
        },
    )
    factors = [["Cước", 1], ["Tiền boa", 2], ["Khoản khác", 3]]
    amount = """SWITCH(SELECTEDVALUE('Factors'[Component]),"Cước",[Cước bình quân],"Tiền boa",[Boa bình quân],"Khoản khác",[Còn lại])"""
    unit = "#,0.000;-#,0.000;0.000"
    table(
        "Factors",
        dict(Component="s", Ordinal="i"),
        factors,
        {
            "Bình quân": (amount, unit),
            "Kỳ gốc": (
                """CALCULATE([Bình quân],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Trước")""",
                unit,
            ),
            "Kỳ sau": (
                """CALCULATE([Bình quân],REMOVEFILTERS('Comparison'[Period]),'Comparison'[Stage]="Sau")""",
                unit,
            ),
            "Chênh bình quân": ("[Kỳ sau]-[Kỳ gốc]", unit),
            "Đóng góp": ("[Chênh bình quân]*[Chuyến mới]", account),
        },
        {"Component": "Ordinal"},
    )
    table(
        "Effects",
        dict(Driver="s", Ordinal="i"),
        [["Số chuyến", 1], ["Thu / chuyến", 2]],
        {
            "Ảnh hưởng": (
                """SWITCH(SELECTEDVALUE('Effects'[Ordinal]),1,[Tác động sản lượng],2,[Tác động mức thu])""",
                account,
            ),
            "Tăng": ("IF([Ảnh hưởng]>0,[Ảnh hưởng])", account),
            "Giảm": ("IF([Ảnh hưởng]<0,[Ảnh hưởng])", account),
        },
        {"Driver": "Ordinal"},
    )
    table(
        "CalendarEffects",
        dict(Driver="s", Ordinal="i"),
        [["Số ngày", 1], ["Thu / ngày", 2]],
        {
            "Theo lịch": (
                """SWITCH(SELECTEDVALUE('CalendarEffects'[Ordinal]),1,[Tác động số ngày],2,[Tác động thu ngày])""",
                account,
            ),
            "Phần tăng": ("IF([Theo lịch]>0,[Theo lịch])", account),
            "Phần giảm": ("IF([Theo lịch]<0,[Theo lịch])", account),
        },
        {"Driver": "Ordinal"},
    )


def analytical_tables():
    companies()
    dispatch()
    riders()
    comparison()
