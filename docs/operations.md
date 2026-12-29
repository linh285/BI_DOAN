# Vận hành kho Yellow Taxi

Chạy lệnh tại thư mục có `docker-compose.yml`. [Hướng dẫn chạy nhanh](../README.md) dùng kho mẫu. Mỗi dự án Compose có hai volume riêng. PostgreSQL lưu Staging, DDS và audit, còn runtime giữ tệp lưu trữ, mẫu, lịch sử Mage và kết quả dbt. Giữ hai volume cùng với `.env` của dự án. Các lệnh dừng bên dưới giữ nguyên dữ liệu.

## Nạp toàn tệp trên một kho mới

Tắt kho mẫu bằng `docker compose stop` nếu đang dùng cùng cổng. Mở một cửa sổ PowerShell mới. Dùng tên dự án riêng để chạy nguyên tháng. Chọn dung lượng theo máy, gồm không gian lưu bản cũ, bảng chờ, Staging, tệp lưu trữ, WAL và chỉ mục. [Đợt nạp trước](verification.md) dùng khoảng 26,55 GB cho riêng cơ sở dữ liệu. Kiểm tra dung lượng trống của ổ chứa Docker trước mỗi đợt.

```powershell
$env:COMPOSE_PROJECT_NAME = 'yellow_full'
python configure.py
python profiling/download_sources.py --full
docker compose up -d --build
docker compose ps
```

Khi đã mở được [giao diện Mage](http://localhost:6789), thử một tháng rồi mới nạp tiếp. Chọn một trong hai cách dưới đây. Tệp tháng 05/2018 phục vụ riêng truy vấn CMT/VTS trong Power BI.

```powershell
docker compose exec -T mage python run.py --full 2023-01
```

```powershell
$months = foreach ($year in 2023..2025) {
    foreach ($month in 1..12) { '{0}-{1:00}' -f $year,$month }
}
docker compose exec -T mage python run.py --full @months
```

Lệnh gửi từng tháng cho Mage và dừng khi có lỗi. Dùng lại cùng lệnh để tiếp tục. Mỗi tháng ghi mã yêu cầu riêng. Tại K1, hệ thống đối chiếu ba phiên bản nguồn, mã xử lý, bộ quy tắc, số dòng, mã tệp, biên số thứ tự và tổng tiền. Khi các điều kiện khớp, lần chạy được ghi Skipped. Nếu có thay đổi, hệ thống dựng lại toàn tháng. Chế độ mẫu bị chặn khi tháng đó đã công bố toàn tệp.

Từ giao diện Mage, mở pipeline `yellow_taxi_etl`, chạy một lần với `{"month":"2023-01","sample":true}` cho mẫu hoặc đổi thành `false` cho toàn tệp. Chỉ dùng một cách khởi chạy mỗi lần. Trong **Pipeline runs**, kiểm tra đủ tám block và xem Logs. Completed chỉ xác nhận Mage đã kết thúc các block được lên lịch. Với tháng nạp mới, kiểm tra `audit.etl_run.status` là Success cùng ba sự kiện `tested`, `publish`, `verified`. Với tháng trùng, Skipped giữ nguyên bản công bố trước.

## Kiểm tra trước khi cập nhật Power BI

```powershell
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/full_months.sql
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/backfill_controls.sql
docker compose exec -T mage python source_controls.py /inputs
```

Lệnh đầu từ chối kho thiếu tháng, có mẫu, đang nạp hoặc có phiên bản quy tắc cũ. Lệnh thứ hai kiểm tra từng phân vùng, cột `reconciled` phải đúng cho cả 36 tháng. Lệnh cuối tạo số đối chứng độc lập tại `/runtime/controls` từ tệp Parquet. Đối chiếu với [bằng chứng đầy đủ](evidence/) và [số liệu theo ngày đón, trả](../powerbi/event_controls.csv) trước khi dựng lại báo cáo. [Quy trình Power BI](../powerbi/README.md) dùng tài khoản đọc riêng.

## Lỗi trong khi chạy

1. Đọc log của khối lỗi trong Mage, sau đó chạy `docker compose exec -T db psql -X -U etl_runner -d yellow -f /database/tests/report.sql`. Chỉ một tháng có thể dùng Staging và work tại một thời điểm.
2. Nếu trạng thái Failed, sửa nguyên nhân và chạy lại tháng. Lỗi COPY hoàn tác giao dịch Staging. Lỗi DQ và kiểm thử dbt chặn công bố. K4 lưu các vị trí xác định được trong `audit.quarantine`.
3. Sau khi khởi động lại, chờ cả hai dịch vụ healthy. Xem Pipeline runs kể cả khi audit còn trống vì yêu cầu có thể đang chờ. Kiểm tra sự kiện cuối trong `audit.event_log` và trạng thái `audit.etl_run`. Nếu Mage báo Completed sau K5, tháng đó vẫn thiếu bước kiểm thử và công bố. Chỉ khi đã xác nhận worker cũ dừng hẳn mới thay 17 bằng mã lượt PostgreSQL và chạy `docker compose exec -T mage python manage.py recover 17`. Running chưa công bố sẽ chuyển Failed để chạy lại. Published được kiểm tra lại theo OID, mã tệp, số dòng và tiền. Nếu lệch, hệ thống đổi ngược và khôi phục vùng. Kết quả đã chốt được giữ nguyên. Trên kho mẫu, dùng lệnh có kiểm tra điều kiện ở [mục F3](../demo_bi/Lenh_demo.txt).
4. Khi cần tra lỗi, lệnh `docker compose exec -T mage python manage.py export 17` xuất mã lần chạy, mã tệp, vị trí và lý do vào `/runtime/exports/rejects-17.csv`. Dữ liệu chi tiết nằm trong cơ sở dữ liệu.

## Điều chỉnh quy tắc

Ví dụ chuyển ngưỡng vận tốc sang 80 dặm/giờ. Chạy khi hệ thống rảnh, giữ nguyên báo cáo đang sử dụng cho tới khi có thông báo Refresh ready. Thao tác thay đổi lịch sử theo từng tháng. Nếu quá trình bị ngắt, lặp lại lệnh rebuild sau khi xử lý lần chạy dang dở.

```powershell
docker compose exec -T mage python -c "from manage import change_rule; change_rule('speed', dict(mph=80))"
docker compose exec -T mage python manage.py rebuild
```

Thay lại 100 và rebuild để áp dụng ngưỡng ban đầu. Các tham số khác gồm `duration.seconds`, `charges.usd`, `dates.start` và `dates.end`. Lệnh rebuild dùng tệp đã lưu theo checksum, chỉ nạp tháng có bộ quy tắc khác. Dừng dịch vụ bằng `docker compose stop`.
