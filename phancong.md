# Phân công đồ án NYC Yellow Taxi · Nhóm 1

## 1. Khảo sát dữ liệu

**Lê Quang Linh (23120291)** tải và kiểm tra SHA-256 của các tệp Parquet, CSV và Shapefile. Lập từ điển dữ liệu, so sánh cấu trúc và kiểu dữ liệu theo tháng, thống kê và giải thích các dị thường D01–D13.

## 2. Phân tích yêu cầu và thiết kế DDS

| Nhóm việc | Thành viên | Phần phụ trách |
|---|---|---|
| Phân tích yêu cầu | Lê Quang Linh | B1–B8. Xác định dữ liệu đầu vào, chỉ tiêu, cách tính và bộ lọc cho từng câu. |
| Phân tích yêu cầu | Nguyễn Khả Như (23120311) | A1–A5. Xác định kỳ so sánh, điều kiện lọc, công thức và cách kiểm chứng kết quả. |
| Data modelling | Nguyễn Thái Hoàng (23120411) | Xác định business process, grain, khóa và loại fact. Thiết kế `fact_yellow_trip`, phân loại measure, kiểm chứng phép tổng hợp và chọn chiến lược SCD cho từng dimension. |
| Data modelling | Đặng Hữu Phú (22120267) | Thiết kế 6 dimension, khóa SK/BK, thuộc tính và phân cấp. Xác định quan hệ với fact và vai trò đón/trả của ngày, giờ, vùng trong Star Schema. |

## 3. Cài đặt ETL

| Thành viên | Mage blocks | Công việc |
|---|---|---|
| Linh | K2 `stage_references`, K3 `stage_trips` | Thiết kế Staging và [ánh xạ cột nguồn → DDS](docs/source_to_target.csv). Chuyển hệ tọa độ, chuẩn hóa tên và kiểu cột, nạp bằng COPY và đối chiếu số dòng. Phụ trách dbt seeds và models staging. |
| Phú | K1 `start_run`, K8 `publish_month` | Cấu hình Docker, Mage, phân quyền PostgreSQL và thiết kế 6 bảng metadata trong `audit`. Quản lý phiên bản tệp, khóa lượt chạy, chống nạp trùng, đổi phân vùng, rollback và chạy lại khi lỗi. |
| Hoàng | K5 `build_dimensions`, K6 `build_fact` | Tạo DDS, partition và index. Viết dbt macros, models intermediate và marts cho 6 dimension và fact. Tra khóa, tính cờ chất lượng, nhận diện giao dịch đối ứng và tối ưu truy vấn. |
| Như | K4 `validate_inputs`, K7 `test_candidate` | Cấu hình 10 quy tắc DQ, cách ly dòng lỗi, viết và chạy 25 dbt tests mỗi tháng. Đối chiếu số dòng và tổng tiền trước khi công bố. |

**Chạy và kiểm thử.** Phú điều phối pipeline cho kho mẫu 3 tháng và kho đầy đủ 36 tháng. Như đối soát hai kho với nguồn và thử các tình huống lỗi trên kho mẫu, gồm lỗi COPY, dbt, mất phản hồi khi đổi phân vùng và nạp lại cùng tệp.

## 4. Dashboard và DAX

Hoàng viết [SQL tổng hợp cho Power BI](powerbi/sql/). Như thiết kế Semantic Model, thiết lập quan hệ giữa 12 bảng và kiểm tra tương tác của 22 slicer trên 5 trang.

Mỗi người làm biểu đồ, bộ lọc và DAX của một trang chính. Cả nhóm chia 74 measure, gồm 38 measure trên bốn trang đầu và 36 measure trên trang **05 · Tăng trưởng**.

| Thành viên | Trang chính | Phần phụ trách trên trang 05 | Tổng measure |
|---|---|---|---:|
| Linh | **01 · Tổng quan** — B1, B8 | Số ngày, doanh thu/ngày, tác động của số ngày và mức thu ngày, biểu đồ `CalendarEffects` | 12 + 7 = **19** |
| Phú | **02 · Thị trường** — B2, B6 phần doanh thu | Mức thu hai kỳ, biến động đơn giá, tác động của sản lượng và mức thu, nhận định và biểu đồ `Effects` | 9 + 9 = **18** |
| Hoàng | **03 · Điều phối** — B4, B6 phần đón/trả, B7 | Số chuyến và doanh thu từng kỳ, kỳ gốc, kỳ mới, chênh lệch tuyệt đối và tỷ lệ thay đổi | 8 + 10 = **18** |
| Như | **04 · Hành khách** — B3, B5 | USD/lượt, cước, tiền boa, khoản còn lại, dặm hợp lệ và biểu đồ `Factors` | 9 + 10 = **19** |

## 5. Phân tích nâng cao

| Thành viên | Câu | Nội dung phân tích |
|---|---|---|
| Linh | A2 | So sánh doanh thu tháng 5 và tháng 6. Giải thích tác động của số ngày và doanh thu bình quân ngày. |
| Như | A1 | So sánh tỷ lệ tiền boa và vận tốc trung bình theo biểu giá. Giải thích điều kiện chọn chuyến cho từng chỉ tiêu. |
| Phú | A3, A5b | Giải thích vì sao doanh thu tăng khi số chuyến gần như không đổi. Xác định tháng đạt đỉnh doanh thu của từng quận. |
| Hoàng | A4, A5a | Phân tích tăng trưởng số chuyến và doanh thu theo tháng, năm. Đối chiếu hai bản đồ để xác định vùng tập trung lượt đón và trả. |

## Hoàn thiện và bàn giao

Mỗi thành viên viết phần báo cáo và chuẩn bị demo cho phần việc của mình.

| Thành viên | Trách nhiệm bàn giao |
|---|---|
| Linh | Ghép và biên dịch báo cáo PDF, rà soát nội dung, bảng phân công và số liệu trước khi nộp. |
| Phú | Hoàn thiện README, hướng dẫn cài đặt, lệnh chạy và kịch bản demo ETL trên Mage. |
| Hoàng | Hoàn thiện sơ đồ kiến trúc, ERD và tài liệu kỹ thuật về mô hình kho, dbt, partition và index. |
| Như | Ghép 5 trang Power BI, xuất PBIX và PDF, chuẩn bị kịch bản demo đủ 13 câu phân tích. |
