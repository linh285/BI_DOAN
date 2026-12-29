# Dữ liệu đầu vào

Chạy từ thư mục chứa `docker-compose.yml` với Python 3.10 trở lên. Dữ liệu lấy từ [NYC TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Chọn một lệnh theo mục đích.

| Lệnh | Tệp chuyến |
|---|---|
| `python profiling/download_sources.py --demo` | 01/2023, 12/2024, 05/2025 |
| `python profiling/download_sources.py` | 9 tệp của đợt khảo sát |
| `python profiling/download_sources.py --full` | 36 tệp 2023–2025 và 05/2018 để đối chiếu hãng |

Mỗi lệnh kiểm tra danh mục vùng và bản đồ, chỉ tải tệp còn thiếu. Trình tải đối chiếu SHA-256 với [bản khảo sát](../profiling/tables/01_source_inventory.csv) và [bảng kiểm tra 36 tháng](../docs/evidence/source_controls.csv). Nếu TLC thay đổi tệp, chương trình báo sai khác để giữ nguyên phiên bản dùng cho báo cáo. Có thể đặt lại bản lưu trữ đã đối chiếu vào đúng đường dẫn rồi chạy lại.

```text
data/
  yellow_tripdata_YYYY-MM.parquet
  taxi+_zone_lookup.csv
  taxi_zones/
    taxi_zones.shp
    taxi_zones.shx
    taxi_zones.dbf
    taxi_zones.prj
    taxi_zones.cpg
```

Docker gắn thư mục này chỉ đọc tại `/inputs`. Mẫu 20.000 dòng và bản sao theo checksum nằm trong volume riêng. Mỗi tệp được định danh bằng SHA-256 trên nội dung. Riêng Shapefile ghép các dòng theo tên tệp chữ thường đã sắp xếp, mỗi dòng gồm SHA-256, hai khoảng trắng, tên và ký tự LF. Giá trị SHA-256 của danh sách đó nhận diện đủ năm thành phần.
