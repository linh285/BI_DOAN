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

## Nạp tháng mới

Giữ trống `TLC_START_MONTH` khi chạy mẫu hoặc tái lập báo cáo 36 tháng. Nếu chỉ cần một tháng, dùng `python run.py --full YYYY-MM` trong container Mage. K1 ưu tiên tệp ở `data/`, sau đó tìm trong `/runtime/downloads` và tải từ TLC nếu thiếu. Ví dụ với tháng 01/2026, tên tệp là `yellow_tripdata_2026-01.parquet`. Bản tải phải đủ byte, có đầu và cuối Parquet hợp lệ, khớp SHA-256 nếu tháng đã có số đối chứng.

Để bật lịch trên **kho riêng**, dùng cửa sổ PowerShell mới ở thư mục dự án đã chạy `python configure.py`. Chọn hai cổng trống. Ví dụ dưới đây xem trước từ tháng 01/2026 trước khi bật tải.

```powershell
$env:COMPOSE_PROJECT_NAME = 'yellow_live'
$env:DB_PORT = '55438'
$env:MAGE_PORT = '6791'
$env:TLC_START_MONTH = ''
docker compose up -d --build --wait
docker compose exec -T mage python sync_months.py --start 2026-01 --plan
```

Kiểm tra danh sách tháng và dung lượng đĩa. Nếu phù hợp, chạy tiếp trong cùng cửa sổ.

```powershell
$env:TLC_START_MONTH = '2026-01'
docker compose up -d --wait mage
```

- Khi Docker đang chạy, [lịch weekly_tlc](../mage/pipelines/yellow_taxi_sync/triggers.yaml) gọi `yellow_taxi_sync` lúc 02:00 thứ Hai theo giờ của Mage. Có thể dùng **Run once** trên pipeline này để chạy ngay. Mỗi tháng đi qua tám block của `yellow_taxi_etl`, lần lượt từng tháng.
- Mage xét từ tháng bắt đầu đến hết tháng trước theo giờ New York. Tháng đã có `Success` trong `audit.current_month` được bỏ qua. Lượt `Running` hoặc `Published` phải kết thúc trước. Kho có tháng mẫu bị chặn đồng bộ.
- Nếu TLC trả HTTP 403 hoặc 404, xem sự kiện `source_unavailable` trong `audit.event_log`. Tháng đó chờ lượt sau. HTTP 403 cũng có thể do quyền truy cập. Lỗi kiểm tra tệp hoặc ETL dừng đợt nạp.
- Để tắt, đặt lại `$env:TLC_START_MONTH = ''` rồi chạy `docker compose up -d --wait mage` khi hết tác vụ. Các biến PowerShell chỉ áp dụng cho cửa sổ đang dùng. Khi tạo lại container, đặt lại đúng tên dự án, cổng và tháng bắt đầu.

**Kho tạo bằng phiên bản SQL cũ.** Chỉ trên kho cần nâng cấp, chờ hết tác vụ, dừng Mage và chạy lệnh dưới đây khi PostgreSQL đang hoạt động. Thay `yellow_live` bằng tên dự án đã kiểm tra. Kho khởi tạo mới đã có sẵn định nghĩa này.

```powershell
docker compose -p yellow_live exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/migrations/001_monthly_partitions.sql
```

**Khi Parquet đổi cấu trúc.** K3 đọc [yellow_trip_schema.yml](../mage/config/yellow_trip_schema.yml) trước khi ghi Staging. Nếu TLC đổi tên cột, thêm tên tương đương vào `aliases`. Nếu đổi kiểu, chỉ thêm kiểu mới vào `accepted_types` sau khi xác nhận phép `cast` hiện có giữ đúng giá trị. Ví dụ `VendorID` kiểu `int32` và `int64` cùng chuyển thành số nguyên. Thiếu cột bắt buộc, trùng hai tên của một cột hoặc gặp kiểu lạ sẽ dừng K3. Nếu thay đổi ý nghĩa, thêm cột đích hoặc cần phép chuyển mới, phải sửa phần xử lý tương ứng. Chạy `docker compose exec -T mage python tests/test_schema.py` rồi thử lại trên kho mẫu.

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
3. Sau khi khởi động lại, chờ cả hai dịch vụ healthy. Xem Pipeline runs kể cả khi audit còn trống vì yêu cầu có thể đang chờ. Kiểm tra sự kiện cuối trong `audit.event_log` và trạng thái `audit.etl_run`. Nếu Mage báo Completed sau K5, tháng đó vẫn thiếu bước kiểm thử và công bố. Chỉ khi đã xác nhận worker cũ dừng hẳn mới thay 17 bằng mã lượt PostgreSQL và chạy `docker compose exec -T mage python manage.py recover 17`. Running chưa công bố sẽ chuyển Failed để chạy lại. Published được kiểm tra lại theo OID, mã tệp, số dòng và tiền. Nếu lệch, hệ thống đổi ngược và khôi phục vùng. Kết quả đã chốt được giữ nguyên. Với dự án `yellow_demo`, làm theo mục [phục hồi kho mẫu](#phục-hồi-kho-mẫu).
4. Khi cần tra lỗi, lệnh `docker compose exec -T mage python manage.py export 17` xuất mã lần chạy, mã tệp, vị trí và lý do vào `/runtime/exports/rejects-17.csv`. Dữ liệu chi tiết nằm trong cơ sở dữ liệu.

Mỗi lần chờ khóa khi công bố, xác minh và phục hồi có giới hạn 10 giây. Nếu hết thời gian, kiểm tra lại trạng thái lượt chạy và chờ giao dịch đang giữ khóa kết thúc. PostgreSQL tự nhả khóa giao dịch khi phiên kết thúc hoặc giao dịch hoàn tác.

### Phục hồi kho mẫu

Xác nhận worker đã dừng và không còn yêu cầu đang chờ. Thay `17` bằng `run_id` từ PostgreSQL. Nếu `trip_file_id` còn NULL, chuyển đến mục K1 bên dưới.

```powershell
docker compose -p yellow_demo exec -T db psql -X -U etl_runner -d yellow -c "SELECT r.run_id,r.source_month,r.status,f.expected_rows,e.details->>'sample' AS sample FROM audit.etl_run r JOIN audit.file_manifest f ON f.file_id=r.trip_file_id JOIN audit.event_log e ON e.run_id=r.run_id WHERE r.run_id=17 AND e.event_type='registered'"
```

Chỉ tiếp tục khi đúng tháng mẫu (01/2023, 12/2024 hoặc 05/2025), `sample=true`, `expected_rows=20000` và trạng thái `Running` hoặc `Published`. Nếu không có dòng kết quả, kiểm tra lại dự án và mã lượt.

```powershell
docker compose -p yellow_demo exec -T mage python manage.py recover 17
```

Đối chiếu kết quả với mục 10 của [README](../README.md). Sau `Failed` hoặc `Restored`, xử lý nguyên nhân và chỉ nạp lại tháng đó. Khi lệnh trả `Verified`, kiểm tra `Success` trong audit.

### K1 dừng trước khi đăng ký tệp

K1 ghi sự kiện `start` cùng giao dịch tạo `run_id`. Nếu chưa có `registered`, đối chiếu mã yêu cầu, tháng và thời điểm với lượt trong Mage trước khi dùng `manage.py recover`.

```sql
SELECT r.run_id, r.source_month, r.started_at, e.details
FROM audit.etl_run r
JOIN audit.event_log e USING (run_id)
WHERE r.status = 'Running' AND r.trip_file_id IS NULL
  AND e.flow_name = 'start_run' AND e.event_type = 'start';
```

Lượt đang tải tệp cũng có thể xuất hiện ở đây. Chỉ phục hồi sau khi xác nhận tiến trình đã dừng. Với kho mẫu, kiểm tra đúng dự án `yellow_demo`, đúng tháng, `sample=true` và `replay=false` trong sự kiện `start`. Nếu các thông tin khớp, thay 17 bằng `run_id` vừa đối chiếu rồi chạy `docker compose -p yellow_demo exec -T mage python manage.py recover 17`. Sau phục hồi, kiểm tra `Failed` và sự kiện `abandoned`, rồi chạy lại đúng tháng.

## Điều chỉnh quy tắc

Ví dụ chuyển ngưỡng vận tốc sang 80 dặm/giờ. Chạy khi hệ thống rảnh, giữ nguyên báo cáo đang sử dụng cho tới khi có thông báo Refresh ready. Thao tác thay đổi lịch sử theo từng tháng. Lệnh `rebuild` kiểm tra cả `audit.etl_run` khi bắt đầu và trước khi ghi `refresh_ready`. Nếu còn `Running` hay `Published`, chờ hoặc phục hồi lượt bị ngắt rồi chạy lại `rebuild`. Các tháng đã khớp bộ quy tắc được bỏ qua.

```powershell
docker compose exec -T mage python -c "from manage import change_rule; change_rule('speed', dict(mph=80))"
docker compose exec -T mage python manage.py rebuild
```

Thay lại 100 và rebuild để áp dụng ngưỡng ban đầu. Các tham số khác gồm `duration.seconds`, `charges.usd`, `dates.start` và `dates.end`. Lệnh rebuild dùng tệp đã lưu theo checksum, chỉ nạp tháng có bộ quy tắc khác. Dừng dịch vụ bằng `docker compose stop`.
