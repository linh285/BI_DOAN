# Kiểm thử kho mẫu sau khi tổ chức lại source

PostgreSQL 16.14, Mage AI, dbt Core 1.8.7 và dbt-postgres 1.8.2 chạy trên Docker. Dự án thử nghiệm `yellow_refactor` dùng volume riêng. Ba lần nạp đầu đọc các vị trí cách đều trong ba tệp có cấu trúc khác nhau. Mỗi dòng trong bảng dưới tương ứng với một lần chạy trong Mage và một bản ghi `audit.etl_run` trong kho thử nghiệm.

| Mage / audit | Tháng | Trạng thái | Giây theo audit | Số dòng công bố | Tổng dương USD | Thu ròng USD | dbt đạt | DQ / Reject |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 / 1 | 2023-01 | Success | 180,25 | 20.000 | 545.605,35 | 541.908,32 | 25 | 10 / 0 |
| 2 / 2 | 2024-12 | Success | 124,11 | 20.000 | 580.756,40 | 570.693,35 | 25 | 10 / 0 |
| 3 / 3 | 2025-05 | Success | 193,58 | 20.000 | 549.648,91 | 538.835,59 | 25 | 10 / 0 |
| 4 / 4 | 2023-01 | Success | 95,96 | 20.000 | 545.605,35 | 541.908,32 | 25 | 10 / 0 |
| 5 / 5 | 2023-01 | Skipped | 0,06 | 0 dòng mới | — | — | — | — |

**Kết quả tại DDS** gồm ba phân vùng có dữ liệu, 60.000 dòng và 1.651.437,26 USD. Lần 4 thay phân vùng 01/2023 sau khi phiên bản source thay đổi. Lần 5 dùng lại đúng tệp mẫu, bộ quy tắc và source. Số dòng, tiền và định danh phiên bản được đối chiếu tại K1. Các mã lần chạy có thể khác khi dựng lại trên máy khác. Thời gian trong bảng tính từ lúc cấp mã tới khi chốt trạng thái ở PostgreSQL, chưa gồm thời gian khởi động Mage hay chờ lịch.

Trong ba lần đầu, 75 kiểm thử dbt đạt và 30 kết quả quy tắc được lưu. Cả 265 mã vùng đều có mặt, 263 vùng có đa giác. Tài khoản BI được đọc khung nhìn phân tích, bị chặn khi đọc bảng cách ly hoặc ghi bảng sự kiện.

## Kiểm thử tháng ngoài kỳ báo cáo

Tệp TLC tháng 01/2026 có 3.724.889 dòng trong bốn nhóm dòng. Mẫu 20.000 dòng được dùng trên hai dự án Docker riêng, tách khỏi kho báo cáo 2023–2025.

| Phép thử | Kết quả quan sát |
|---|---|
| Nạp 01/2026 trên `yellow_sync_check_26` | Mage hoàn thành 8/8 block. K4, K7 và K8 cùng ghi nhận 20.000 dòng, 585.741,94 USD. Đạt 25/25 kiểm thử dbt. PostgreSQL gắn phân vùng `fact_yellow_trip_2026_01`. |
| Chạy lại | Lượt 2 ghi `Skipped`. Số dòng và tổng tiền giữ nguyên. Bộ điều phối từ chối nạp tự động trên kho đã có dữ liệu mẫu. |
| Giả lập ngắt K1 trước khi đăng ký tệp | Lượt 3 có `start`, chưa có `registered`. Đối chiếu `request_id`, chạy `recover` khi tiến trình đã dừng và xác nhận `Failed`. Phân vùng 01/2026 giữ nguyên. |
| Thử lịch trên `yellow_sync_clock_26` | Dùng lại mẫu 01/2026 với tên tệp 11/2026 trên mạng Docker nội bộ. Lịch đã đăng ký. Kích hoạt thủ công `yellow_taxi_sync` gọi `yellow_taxi_etl`, đủ tám block, 25 kiểm thử dbt, 10 kết quả quy tắc, 0 Reject. Lần quét sau trả danh sách rỗng. |

Đợt này đạt 19 kiểm thử Python, gồm 8 về tải tệp, 7 về cấu trúc và chuyển kiểu, cùng 4 ca lỗi Python ở bảng dưới.

## Tái lập báo cáo khi kho có thêm tháng 01/2026

Kho thử PostgreSQL 16 dùng 36 phân vùng từ 01/2023 đến 12/2025, mỗi tháng một chuyến 10 USD. Phân vùng thứ 37 chứa một chuyến 999 USD có ngày đón và trả trong tháng 12/2025. Đây là dữ liệu giả lập để kiểm tra ranh giới kỳ báo cáo.

| Phép thử | Kết quả |
|---|---|
| Trích xuất khi có thêm tệp 01/2026 | Trước khi lọc tháng nguồn, cả bảy truy vấn chuyến đều lấy 37 dòng và 1.359 USD. Sau khi sửa, kết quả là 36 dòng và 360 USD. |
| Tách phân vùng 01/2026 rồi trích xuất lại | Cả tám CSV, gồm cả danh mục vùng, khớp từng byte với kết quả sau sửa ở kho 37 phân vùng. Chuyến đón 31/12 và trả ngày 01/01 vẫn được nhóm theo hai thời điểm riêng. |
| Thiếu tháng bắt buộc, dùng mẫu, thiếu phân vùng hoặc còn lượt đang nạp | `full_months.sql` chặn đủ bốn tình huống. |
| Gây lỗi truy vấn Calendar sau khi Activity đã xuất xong | Tám CSV trước lần chạy vẫn giữ nguyên. |

Trên kho mẫu 20.000 dòng, nhóm mô phỏng ngắt K1 trước khi đăng ký tệp. Lệnh `rebuild` giữ việc làm mới ở trạng thái chờ cho đến khi phục hồi lượt bị ngắt. Hai phiên PostgreSQL thử tranh chấp khóa dòng và khóa tháng. Thời gian chờ lần lượt là 10,0 và 10,1 giây. Sau khi giao dịch kết thúc, phiên khác lấy lại được khóa. Cả sáu phép thử rollback đạt khi có sẵn bảng `work.candidate` từ tình huống lỗi giả lập.

Trên kho riêng `yellow_review_sample`, lượt 10 nạp lại mẫu 01/2026 qua đủ 8 block Mage, đạt 25/25 kiểm thử dbt và ghi 10 kết quả DQ, không có `Reject`. Lượt 11 dùng cùng tệp và cùng phiên bản xử lý nên ghi `Skipped`. DDS vẫn có 20.000 dòng, `row_ordinal` từ 1 đến 20.000 và tổng `total_amount` là 585.741,94 USD. Không còn lượt nào ở trạng thái `Running` hoặc `Published`.

## Kết quả kiểm thử lỗi

| Cách thử | Điều kiện đạt đã quan sát |
|---|---|
| SQL · Khởi tạo thêm một lượt đang chạy | Chỉ mục duy nhất chặn lượt thứ hai. |
| SQL · Số khách 1,5 và loại cước 900 | Một dòng bị cách ly với cả hai mã numeric, codes. Chặn công bố. |
| SQL · Đặt kết quả balance thành Reject | Giữ nguyên phân vùng cũ. |
| SQL · Đổi OID trong sự kiện tested | Bảng khác với bảng đã kiểm thử bị từ chối. |
| SQL · Gắn sai ràng buộc tháng | PostgreSQL hủy giao dịch, giữ OID ban đầu. |
| SQL · Đổi ngược sau khi gắn bản mới | Khôi phục đúng OID và số dòng của phân vùng cũ. |
| Python · Tháng hoặc chế độ sai | K1 dừng trước khi tạo lượt. |
| Python · COPY số nguyên không hợp lệ sau TRUNCATE | PostgreSQL hoàn tác, số dòng và tổng tiền Staging bằng trước khi thử. |
| Python · Giả lập dbt trả mã lỗi | K7 gọi ghi lỗi balance và chuyển tiếp ngoại lệ. |
| Python · Giả lập mất phản hồi | K8 kiểm tra trạng thái. Published dẫn tới xác minh, Running báo lỗi. Mỗi nhánh chỉ gọi thao tác đổi phân vùng một lần. |

Cả 10 tình huống đạt. [Kịch bản SQL](../database/tests/rollback.sql) chạy trên kho mẫu trong giao dịch có ROLLBACK. [Bộ thử Python](../mage/tests/test_failures.py) kiểm tra trực tiếp COPY và mô phỏng hai lỗi giao tiếp ở K7, K8. [Kiểm tra sau nạp](../database/tests/verify.sql) đạt cả trước và sau thử lỗi. [Kiểm tra đủ 36 tháng](../database/tests/full_months.sql) đã từ chối kho mẫu theo đúng điều kiện bảo vệ nguồn Power BI.

## Chạy lại kịch bản trên kho riêng yellow_demo

Đợt chạy ngày 27/12/2026 dùng bản giải nén của gói nộp, Docker Engine 29.1.3, PostgreSQL 16.14 và Mage AI 0.9.78. Hai volume riêng là `yellow_rehearsal_database` và `yellow_rehearsal_runtime`. Bảng dưới dùng mã của đợt này. Bảng ở mục 7.6 của báo cáo thuộc đợt `yellow_refactor` nêu ở đầu tài liệu.

| Mage / audit | Tháng | Block hoàn tất trên Mage | Trạng thái PostgreSQL | Giây theo audit | Dòng công bố mới | Thu ròng mới (USD) | dbt đạt | DQ / Reject |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 / 1 | 2023-01 | 5/8 | Failed sau phục hồi | 342,53 | 0 | — | — | 4 / 0 |
| 2 / 2 | 2023-01 | 8/8 | Success | 162,02 | 20.000 | 541.908,32 | 25 | 10 / 0 |
| 3 / 3 | 2024-12 | 8/8 | Success | 86,50 | 20.000 | 570.693,35 | 25 | 10 / 0 |
| 4 / 4 | 2025-05 | 8/8 | Success | 87,47 | 20.000 | 538.835,59 | 25 | 10 / 0 |
| 5 / 5 | 2025-05 | 8/8 | Skipped | 0,10 | 0 | — | — | — |

**Lượt gián đoạn.** Khi Docker khởi động lại, Mage nhận tiếp yêu cầu 01/2023 đang chờ. Lượt 1 có trạng thái Completed trong Mage sau `build_dimensions`, chỉ có năm block. PostgreSQL còn Running, chưa có `publish` và DDS trống. Sau khi xác nhận worker đã dừng và đúng lượt mẫu, nhóm chạy `manage.py recover 1`. Nhật ký ghi `abandoned`, trạng thái chuyển Failed. Lượt 2 dùng lại tệp số 1 và hoàn tất. Thời gian lượt 1 bao gồm khoảng chờ khép lượt.

**Công bố.** Mỗi lượt 2–4 có đủ tám block, đúng một sự kiện `tested` với 25 test, một `publish`, một `verified` và 20.000 vị trí liên tiếp. Ba tháng khớp 60.000 dòng và 1.651.437,26 USD. Có 265 vùng, 263 đa giác. Mẫu 05/2025 có 14.790 dòng khai số khách, 5.210 dòng cùng thiếu số khách và mã cước, 19.088 dòng hợp lệ để tính tốc độ. Trong 912 dòng bị loại khi tính tốc độ có 288 dòng sai thời lượng. Kế hoạch truy vấn theo tháng 05/2025 chỉ quét `fact_yellow_trip_2025_05` trong 36 phân vùng.

**Gửi trùng và thử lỗi.** Lượt 5 đi qua tám block ở Mage. K1 đặt cờ bỏ qua nên chỉ K1 ghi sự kiện vào audit. Không có lần công bố mới. OID ba phân vùng lần lượt là 27873, 28797 và 29923 trước và sau khi gửi trùng, cũng như sau sáu thử lỗi SQL có ROLLBACK và bốn kiểm thử Python. Cả mười trường hợp đạt. Kiểm tra quyền, số dòng và tổng tiền sau thử lỗi đều khớp. Nhóm dừng hai dịch vụ và giữ hai volume.

**Kiểm tra riêng quy tắc.** Truy vấn chỉ đọc dùng biểu thức của model `fact_yellow_trip` trên một chuyến giả lập 9 dặm trong 360 giây. Khi ngưỡng đổi từ 100 xuống 80 mph, cờ tốc độ đổi từ đúng sang sai, cả hai kết quả vẫn có một dòng và 12,50 USD. Hàm `is_current` yêu cầu dựng lại khi đổi ID tệp hoặc ngưỡng. Trong phép thử mô phỏng `manage.rebuild`, lần đầu gián đoạn ở tháng thứ hai, lần tiếp theo chỉ xử lý tháng còn thiếu rồi ghi `refresh_ready`. Bộ quy tắc trong kho giữ nguyên.

**Cách kiểm tra.** Lệnh `run.py` gọi trực tiếp bộ điều phối Mage. Nhóm đối chiếu lịch sử `PipelineRun`, trạng thái các block và các bảng audit. Bảng `audit.event_log` ghi nhận 21 sự kiện cho lượt 4. Trang web Mage yêu cầu đăng nhập để xem Pipeline runs và Logs.

## Kiểm chứng trên Power BI Desktop

Ngày 27/12/2026, nhóm kiểm tra báo cáo `NYC_Taxi.pbix` bằng bản sao trên Power BI Desktop. Nhóm chạy 40 truy vấn DAX chỉ đọc qua ADOMD và thao tác trực tiếp 22 bộ lọc trên 5 trang theo kịch bản B1–B8 và A1–A5. Cả 13 câu khớp ở các trường hợp dưới đây. Các thẻ, bảng và biểu đồ dùng dữ liệu đã lưu trong PBIX. Nhóm đóng bản sao bằng **Don't save**, giữ nguyên kết nối và dữ liệu Import. Lần kiểm tra này không chạy Refresh.

Khi đổi một lựa chọn trong ô nhiều giá trị, bấm lại mục đang chọn để bỏ dấu trước. Nếu đã đánh dấu **Select all**, bấm 18 sẽ loại giờ 18. Tại Manhattan, thao tác đó cho 2.425.250.622,19 USD ở 23 giờ còn lại. Bỏ hết dấu rồi chỉ chọn 18 cho 193.786.874,53 USD, đúng mục A5b.

| Câu | Kết quả đối chiếu | Cách đọc khi trình bày |
| --- | --- | --- |
| B1 | 16/05/2024 có 143.801 chuyến, 159.770 lượt khách, 125.237 chuyến khai số khách. | Thẻ Có số khách hiển thị 87,09%. Số 125.237 lấy từ tổng cột `Known` bằng DAX. |
| B2 | Manhattan ngày 16/05/2018 lúc 18 giờ, VTS thu 160.979,21 USD và CMT thu 119.671,10 USD. | Chọn từng hãng, sau đó bỏ lọc hãng để so hai dòng. Queens thu 57.050,03 USD, gồm 42,41 USD của một chuyến Mã 4. |
| B3 | Brooklyn tháng 05/2023 có 15.483 trên 26.761 chuyến trả thẻ. | Tỷ trọng là 57,86% khi chọn All và 100% khi chỉ giữ Thẻ. |
| B4 | 18 giờ có 9.133.161 lượt đón và 9.417.448 lượt trả. Thứ Năm và tháng 05/2025 dẫn đầu từng nhóm. | Xóa lựa chọn quận và tháng khi so các khung giờ trên toàn kỳ. |
| B5 | Giá chuẩn từ 1 đến dưới 3 dặm có 41.432.669, 10.443.156 và 820.436 chuyến. | Chọn lần lượt 1 khách, 2–4 khách rồi 5+ khách. |
| B6 | Queens tháng 01/2023 có 286.635 lượt đón, 161.552 lượt trả và 19.283.403,76 USD. | Chọn lại cùng quận và tháng khi chuyển từ trang 02 sang 03. |
| B7 | Top 5 dẫn đầu là 237 → 236 với 840.635 lượt. Tuyến 161 → 237 có 396.382 lượt. | Chọn Liên vùng, tuyến 161 → 237 từ hạng 5 lên hạng 3. |
| B8 | 128.202.401 lượt đón, 3.547.312.744,24 USD và 27,67 USD/chuyến. | Dùng ngày đón. Tháng 05/2023 có 3.513.664 chuyến và 101.766.021,28 USD. |
| A1 | Giá chuẩn đạt 10,39 mph và 25,87% boa. Giá JFK đạt 22,62 mph và 19,95%. | Cước thỏa thuận từ 1 USD cho tỷ lệ 16,05%, so với 198,43% trên toàn mẫu đủ điều kiện. |
| A2 | Từ 05 đến 06/2025 giảm 5.036.874,05 USD. Hai cách phân rã đều khớp số này. | So với tháng 5 thì tháng 6 giảm 4,08%. So với tháng 6 thì tháng 5 cao hơn 4,25%. |
| A3 | Ngày 18 so với 11/01/2023 tăng 34 chuyến và 91.519,46 USD. | Riêng sản lượng góp 887,03 USD. Cước đóng góp 68.123,17 USD trong phần thay đổi mức thu. |
| A4 | 05/2025 so cùng kỳ tăng 23,31% chuyến và 16,82% thu. Cả năm tăng 18,35% chuyến và 14,42% thu. | Đổi lựa chọn từ Tháng sang Cùng kỳ rồi Năm. |
| A5a | Vùng 132 có 6.044.719 lượt đón và 1.413.841 lượt trả. Vùng 236 có 5.201.285 lượt đón và 5.409.563 lượt trả. | Lọc riêng từng vùng ở Vùng taxi, đọc hai cột trong Lượt theo vùng taxi cùng hai bản đồ. |
| A5b | Manhattan đạt đỉnh 18 giờ với 193.786.874,53 USD. Queens đạt đỉnh 16 giờ với 62.202.413,28 USD. | Xóa tháng và hãng trước khi so tổng thu theo giờ của mỗi quận. |

## Đối chiếu độc lập

- [Kiểm tra nguồn](../profiling/verify_sources.py) khớp 15 tệp theo kích thước và SHA-256, khớp cấu trúc cùng hai thống kê tiền âm và cự ly 0 của chín tệp có 39.108.677 dòng.
- [Bằng chứng gốc](verification.md) đối chiếu đủ 36 tháng. Số liệu đầy đủ sử dụng các lần chạy lịch sử, mỗi lần 24 kiểm thử dbt.
- [Kiểm tra Power BI](../powerbi/check_release.py) đạt 5 trang, 63 đối tượng, 12 bảng, 74 thước đo, 62 cặp so sánh. SHA-256 của PBIX trước và sau khi tổ chức lại source đều là `39213B6DD04CF6F0B8FB6F2303F3A7ED57F65010B3089D372F1ADEA3EF555DB0`.
