from canvas import (
    add,
    box,
    chart,
    color,
    endpage,
    filters,
    grid,
    ink,
    kpis,
    line,
    muted,
    obj,
    page,
    panel,
    region_map,
    rule,
    save,
    selector,
    teal,
    text,
    white,
)
from model import calendar
from graphics import palette
from analyses import analytical_tables
from template import template


def overview():
    t = "CalendarTrips"
    page(
        "Tổng quan",
        "Hiệu quả khai thác",
        "Sản lượng, hành khách và doanh thu theo ngày đón",
        "Dữ liệu từ 01/2023 đến 12/2025, tính theo ngày đón. Chọn tháng và ngày để xem một ngày cụ thể. Lượt khách chỉ tính trên các chuyến có khai báo.",
    )
    filters(t, [("Year:Năm", 440, 92), ("Month:Tháng đón", 500, 139), ("Day:Ngày trong tháng", 500, 185)])
    kpis(
        t,
        [
            ("Doanh thu ròng · USD", "Doanh thu", 2),
            ("Số chuyến", "Số chuyến", 0),
            ("Khách đã ghi nhận", "Hành khách", 0),
            ("Có số khách", "Biết số khách", 2),
            ("USD / chuyến", "USD mỗi chuyến", 2),
        ],
    )
    chart(
        t,
        "lineChart",
        panel(32, 286, 540, 279, "Doanh thu theo tháng  ·  USD"),
        "MonthNo:Tháng",
        "$Doanh thu",
        "Year:Năm",
    )
    chart(
        t,
        "lineChart",
        panel(
            586,
            286,
            886,
            279,
            "Nhịp đón khách trong tháng",
            "Số chuyến bình quân theo ngày trong tháng, mỗi đường là một năm.",
        ),
        "Day:Ngày",
        "$Chuyến mỗi ngày",
        "Year:Năm",
    )
    chart(
        t,
        "clusteredBarChart",
        panel(32, 579, 469, 270, "Sản lượng theo năm", "Số chuyến và lượt khách đã khai báo"),
        "Year:Năm",
        "$Số chuyến|$Hành khách",
    )
    grid(
        t,
        panel(
            515,
            579,
            957,
            270,
            "Đối soát kết quả tháng  ·  USD",
            "Doanh thu ròng giữ nguyên cả giao dịch âm trong tổng tiền TLC công bố.",
        ),
        "Month:Tháng|$Số chuyến:Chuyến|$Hành khách:Khách|$Biết số khách:Có số khách|$Chuyến mỗi ngày:Chuyến/ngày|$Tiền dương:Tổng dương|$Điều chỉnh âm:Khoản âm|$Doanh thu:Thu ròng|$Thu mỗi ngày:USD/ngày|$USD mỗi chuyến:USD/lượt",
        "Month",
        False,
        11,
    )
    endpage()


def markets():
    t = "Companies"
    page(
        "Thị trường",
        "Doanh thu theo địa bàn",
        "So sánh nhà cung cấp trên cùng địa bàn và khung giờ",
        "Chọn kỳ 05/2018 để so CMT và VTS. Mã 2 giữ nguyên nhãn số trong 2023–2024 và mang tên Curb trong 2025. EWR và các mã đặc biệt nằm ngoài bảng năm quận.",
    )
    filters(
        t,
        [
            ("Scope:Kỳ", 234, 55, "2023–2025", True),
            ("Year:Năm", 158, 54),
            ("Month:Tháng", 197, 67),
            ("Day:Ngày", 156, 59),
            ("Hour:Giờ", 147, 48),
            ("Borough:Quận đón", 315, 99),
            ("Company:Hãng", 233, 61),
        ],
    )
    kpis(
        t,
        [
            ("Doanh thu ròng · USD", "Thu theo hãng", 2),
            ("Chuyến đón", "Chuyến theo hãng", 0),
            ("Mức thu mỗi chuyến · USD", "USD theo hãng", 2),
        ],
    )
    chart(
        t,
        "clusteredBarChart",
        panel(32, 286, 500, 277, "Doanh thu theo nơi đón  ·  USD"),
        "Borough:Quận",
        "$Thu theo hãng",
        sort="$Thu theo hãng",
        desc=True,
        col=teal,
    )
    chart(
        t,
        "lineChart",
        panel(
            546,
            286,
            926,
            277,
            "Khung giờ tạo doanh thu  ·  USD",
            "Đường theo giờ đón của từng nhà cung cấp",
        ),
        "Hour:Giờ",
        "$Thu theo hãng",
        "Company:Hãng",
    )
    grid(
        t,
        panel(
            32,
            577,
            808,
            272,
            "Doanh thu năm quận theo tháng  ·  USD",
            "Chọn hãng để xem đóng góp của hãng đó tại từng quận.",
        ),
        "Month:Tháng|$Manhattan|$Queens|$Brooklyn|$Bronx|$Staten Island",
        "Month",
        False,
        11,
    )
    grid(
        t,
        panel(
            854,
            577,
            618,
            272,
            "Hiệu quả của từng nhà cung cấp",
            "Xếp theo doanh thu ròng trong phạm vi đang chọn",
        ),
        "Company:Hãng|$Chuyến theo hãng:Chuyến|$Thu theo hãng:Doanh thu (USD)|$USD theo hãng:USD/chuyến|$Tỷ lệ doanh thu:Tỷ trọng",
        "$Thu theo hãng",
        True,
        11,
    )
    endpage()


def dispatch():
    page(
        "Điều phối",
        "Điểm nóng và luồng di chuyển",
        "Theo dõi hai đầu chuyến và chọn tuyến cần ưu tiên",
        "Giờ và thứ lọc lượt trên bản đồ. Xếp hạng tuyến theo tháng đón và nơi đi, chỉ tính cặp có hai vùng xác định. Mã 264, 265 vẫn có trong bảng vùng và tổng tháng.",
    )
    filters(
        "TaxiAreas",
        [
            ("ServiceMonths.Month:Tháng", 290, 79),
            ("Borough:Quận", 306, 70),
            ("Zone:Vùng taxi", 570, 103),
            ("LimitN.TopN:Top tuyến", 274, 113, 10, True),
        ],
    )
    region_map(32, "Nơi đón", "Bản đồ đón")
    region_map(420, "Nơi trả", "Bản đồ trả")
    box(32, 558, 763, 54, white, 9, line)
    for j, tag in enumerate(
        [
            "<1 nghìn",
            "1–<10 nghìn",
            "10–<50 nghìn",
            "50–<200 nghìn",
            "0,2–<1 triệu",
            "1–<3 triệu",
            "≥3 triệu",
        ]
    ):
        x = 46 + j * 105
        box(x, 570, 99, 8, "#" + palette[j], 3)
        text(x + 49, 593, tag, 14, ink, False, "mm", 100)
    chart(
        "Flow",
        "lineChart",
        panel(809, 178, 663, 226, "Nhu cầu theo giờ"),
        "Hour:Giờ",
        "$Lượt đón|$Lượt trả",
    )
    chart(
        "Flow",
        "clusteredColumnChart",
        panel(809, 416, 663, 196, "Nhịp hoạt động trong tuần"),
        "Weekday:Thứ",
        "$Lượt đón|$Lượt trả",
    )
    grid(
        "Flow",
        panel(32, 625, 440, 224, "Lượt theo vùng taxi"),
        "TaxiAreas.Zone:Vùng|$Lượt đón:Đón|$Lượt trả:Trả",
        "$Lượt đón",
        True,
        10,
    )
    grid(
        "Flow",
        panel(484, 625, 311, 224, "Cân đối từng tháng"),
        "ServiceMonths.Month:Tháng|$Lượt đón:Đón|$Lượt trả:Trả",
        "ServiceMonths.Month",
        False,
        10,
    )
    panel(809, 625, 663, 224, "Tuyến đông khách")
    selector("Routes", "Kind:Loại tuyến", 1060, 627, 398, caption=106)
    grid(
        "Routes",
        (821, 680, 639, 159),
        "Route:Tuyến|Origin:Vùng đi|Destination:Vùng đến|$Lượt Top N:Lượt|$Tiền Top N:USD",
        "$Lượt Top N",
        True,
        10,
    )
    endpage()


def riders():
    t = "Tariffs"
    page(
        "Hành khách",
        "Hành vi và giá cước",
        "Cơ cấu thanh toán, nhóm đi cùng và hiệu quả theo biểu giá",
        "Boa là trung bình tỷ số boa/cước của từng chuyến thẻ đủ điều kiện. Cột ≥ 1 USD giới hạn cước tối thiểu. Vận tốc chỉ tính chuyến hợp lệ. Ô trống nghĩa là thiếu mẫu.",
    )
    filters(
        t,
        [
            ("Month:Tháng", 205, 70),
            ("Borough:Quận đón", 266, 93),
            ("Method:Thanh toán", 260, 104),
            ("Party:Nhóm", 227, 67),
            ("Rate:Biểu giá", 268, 77),
            ("Distance:Cự ly", 214, 60),
        ],
    )
    kpis(
        t,
        [
            ("Số chuyến", "Lượt đi", 0),
            ("USD / chuyến", "USD theo nhóm", 2),
            ("Boa trên cước", "Boa gốc", 2),
            ("Vận tốc · dặm/giờ", "Tốc độ mph", 2),
        ],
    )
    chart(
        t,
        "hundredPercentStackedBarChart",
        panel(32, 286, 690, 280, "Cơ cấu thanh toán ở từng quận"),
        "Borough:Quận",
        "$Lượt đi",
        "Method:Hình thức",
    )
    chart(
        t,
        "columnChart",
        panel(736, 286, 736, 280, "Quy mô nhóm khách theo cự ly  ·  dặm"),
        "Distance:Cự ly",
        "$Lượt đi",
        "Party:Nhóm khách",
    )
    grid(
        t,
        panel(
            32, 580, 494, 269, "Thanh toán trong kỳ", "Chọn quận hoặc tháng để xem số chuyến chi tiết."
        ),
        "Method:Hình thức|$Lượt đi:Chuyến|$Tỷ trọng|$Số tiền nhóm:USD|$USD theo nhóm:USD/lượt",
        "$Lượt đi",
        True,
        10,
    )
    grid(
        t,
        panel(
            540,
            580,
            932,
            269,
            "Mức boa và vận tốc theo biểu giá",
            "Hai chỉ tiêu dùng mẫu riêng. Chọn một dải cự ly ở biểu đồ phía trên để so các chuyến tương đồng.",
        ),
        "Rate:Biểu giá|$Lượt đi:Chuyến|$Mẫu boa:Chuyến thẻ|$Boa gốc:Boa/cước|$Boa từ 1 USD:≥ 1 USD|$Mẫu tốc độ:Mẫu tốc độ|$Tốc độ mph:Dặm/giờ",
        "Rate",
        False,
        10,
    )
    endpage()


def drivers():
    t = "Comparison"
    page(
        "Tăng trưởng",
        "Động lực tăng trưởng",
        "Xác định phần thay đổi do sản lượng, lịch và mức thu",
        "Hai cách phân rã cùng giải thích một chênh lệch doanh thu. Đọc riêng từng biểu đồ. Khoản khác bằng tổng tiền công bố trừ cước và tiền boa. Đơn vị tiền tệ là USD.",
    )
    selector(t, "Pair:Kỳ gốc → kỳ so sánh", 32, 108, 544, "Tháng · 2025-05 → 2025-06", True, 211)
    rule(587, 119, 587, 153)
    text(
        610,
        135,
        "Tháng liền kề     /     Cùng kỳ năm trước     /     Hai năm     /     Hai ngày gần bằng số chuyến",
        17,
        muted,
        False,
        maxw=842,
    )
    kpis(
        t,
        [
            ("Chênh doanh thu · USD", "Chênh thu", 2),
            ("Tăng trưởng doanh thu", "Thay đổi thu", 2),
            ("Chênh số chuyến", "Chênh chuyến", 0),
            ("Tăng trưởng chuyến", "Thay đổi chuyến", 2),
            ("Thay đổi USD / chuyến", "Biến động đơn giá", 2),
        ],
    )
    chart(
        "Effects",
        "barChart",
        panel(
            32,
            286,
            713,
            264,
            "Theo sản lượng  ·  USD",
            "Giữ mức thu gốc để đo tác động của số chuyến, sau đó tính phần do mức thu.",
        ),
        "Driver:Yếu tố",
        "$Tăng|$Giảm",
        labels=True,
    )
    chart(
        "CalendarEffects",
        "barChart",
        panel(
            759,
            286,
            713,
            264,
            "Theo lịch  ·  USD",
            "Đo phần do số ngày khác nhau trước khi so mức thu mỗi ngày.",
        ),
        "Driver:Yếu tố",
        "$Phần tăng:Tăng|$Phần giảm:Giảm",
        labels=True,
    )
    grid(
        t,
        panel(
            32,
            564,
            762,
            198,
            "Quy mô và mức thu hai kỳ",
            "Quãng đường bình quân chỉ xét các chuyến đủ điều kiện tính vận tốc.",
        ),
        "Period:Kỳ|$Số ngày:Ngày|$Chuyến kỳ:Chuyến|$Tổng kỳ:Tổng USD|$USD / ngày|$USD / lượt|$Dặm hợp lệ:Dặm/lượt",
        "Period",
        False,
        11,
    )
    grid(
        "Factors",
        panel(
            808,
            564,
            664,
            198,
            "Các khoản tạo chênh lệch  ·  USD",
            "Chênh lệch mỗi chuyến nhân số chuyến kỳ sau cho ra đóng góp.",
        ),
        "Component:Khoản|$Kỳ gốc|$Kỳ sau|$Chênh bình quân:Δ USD/lượt|$Đóng góp:Đóng góp",
        "Component",
        False,
        11,
    )
    box(32, 776, 1440, 73, "#D8EFEA", 12)
    box(32, 776, 7, 73, teal, 3)
    text(53, 812, "NHẬN ĐỊNH", 16, teal, True)
    rule(172, 795, 172, 830, "#9DCEC6")
    add(
        t,
        "card",
        (183, 783, 1274, 58),
        {"Values": "$Nhận định"},
        opts=dict(labels=obj(fontSize=15, color=color(ink)), categoryLabels=obj(show=False)),
    )
    endpage()


if __name__ == "__main__":
    calendar()
    analytical_tables()
    overview()
    markets()
    dispatch()
    riders()
    drivers()
    save()
    template()