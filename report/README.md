# Kho dữ liệu NYC Yellow Taxi

Mở `main.pdf` ở thư mục gốc để đọc hoặc `powerbi/NYC_Taxi.pbix` để lọc số liệu. Mục 8 sử dụng năm trang xuất từ Power BI Desktop theo đúng thứ tự trong PBIX.

## Nội dung

- Mục 1–3 trình bày 36 tệp đã nạp, chín tệp khảo sát cấu trúc và tám tệp dùng để đo dị thường trong giai đoạn 2023–2025. Chọn mã D01–D13 trong PDF để đến bảng xử lý.
- Mục 4 trình bày bảy bước thiết kế, loại bảng sự kiện, sáu chiều, phân cấp và cách tổng hợp chỉ tiêu.
- Mục 5 trình bày cách Mage tìm tháng còn thiếu, tám block ETL, các mô hình dbt và sáu bảng audit. Mục 5.7 giải thích sáu trạng thái lần nạp, cách tìm lỗi và khi nào cần chạy lại hoặc dùng `recover`. Xem [hướng dẫn vận hành](../docs/operations.md) để cấu hình lịch và xử lý sự cố.
- Mục 6 trình bày cách đưa các trường nguồn vào Staging và DDS. Mục 6.1 minh họa cách tra mã nghiệp vụ để lấy khóa thay thế. Mục 6.2 giải thích cách ghép tên vùng với ranh giới.
- Mục 7.1 giải thích từng phép kiểm tra dbt và ghi riêng kết quả trên kho 36 tháng và kho mẫu. Mục 7.2 trình bày mười quy tắc chất lượng, kết quả kiểm tra Power BI và ảnh hưởng của chỉ mục đến truy vấn trên mẫu.
- Mục 8 trình bày Semantic Model, năm dashboard và 74 Measures DAX theo từng trang. Mục 8.7 và 8.8 tổng hợp B1–B8, A1–A5 theo trang, bộ lọc, thước đo và số liệu.
- Mục 9–10 gồm kết luận và tài liệu tham khảo.

## Biên dịch

Cần Tectonic hoặc XeLaTeX cùng các gói khai báo trong `main.tex`. Phông chính là Times New Roman. Phông dự phòng là TeX Gyre Termes. Từ thư mục gốc của đồ án, chạy một trong hai lệnh sau.

```powershell
./report/build_report.ps1
./report/build_report.ps1 -Engine xelatex
```

Khi đã có bộ gói Tectonic trong bộ nhớ đệm, thêm `-Offline` để biên dịch ngoại tuyến. Script tự sao chép bản xuất Power BI vào thư mục ảnh khi tệp có sẵn và cập nhật `main.pdf` ở thư mục gốc sau khi biên dịch thành công. Nếu dữ liệu thay đổi, xuất lại năm trang Power BI và cập nhật các bảng trong `report/sections/` trước khi biên dịch. Sơ đồ TikZ nằm trong `figures/`.

## Đối chứng

- `queries/controls.sql` đối chiếu chỉ tiêu trong DDS. Cả ba tệp SQL chỉ xét tháng nguồn trong kỳ 01/2023–12/2025. Trong kết quả nhóm theo tháng đón, kỳ sự kiện NULL chỉ những dòng có thời điểm đón nằm ngoài 36 tháng này.
- `queries/timings.sql` và `queries/audit_summary.sql` đọc nhật ký, tổng kiểm soát, các quy tắc và cờ chất lượng. Truy vấn minh họa lấy lượt hiện hành của tháng 05/2023, tương ứng lượt 14 trong lần nạp được báo cáo. Dùng tài khoản ETL có quyền đọc audit.
- `database/tests/rollback.sql` kiểm tra chặn lỗi và khôi phục trong kho mẫu tách biệt.
- Bảng ánh xạ gốc ở `docs/source_to_target.csv`, kết quả khảo sát ở `profiling/tables/`. Có thể đọc DAX trong Power BI Desktop hoặc trong các tệp TMDL sau khi [dựng lại mô hình](../powerbi/README.md). Chạy `python powerbi/check_release.py --pbix` từ thư mục gốc để đối soát bản Power BI.
