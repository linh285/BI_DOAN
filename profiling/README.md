# Khảo sát dữ liệu Yellow Taxi

[Mục 2–3 của báo cáo](../main.pdf) ghi nhận **39.108.677 dòng** từ chín tệp Parquet. Tám tệp đại diện giai đoạn 2023–2025 có 29.883.889 dòng. Tháng 05/2018 được khảo sát riêng để đối chiếu nhà cung cấp CMT và VTS. Danh mục có 265 mã vùng, trong đó 263 vùng có đa giác.

## Tệp dùng để kiểm tra

- [Danh mục nguồn](tables/01_source_inventory.csv) lưu tên tệp, kích thước, số dòng và SHA-256.
- [Lược đồ Parquet](tables/04_schema_comparison.csv) dùng để so tên và kiểu từng cột.
- [Số liệu đối chứng](tables/verification.csv) dùng để kiểm tra số chuyến có tổng tiền âm và quãng đường bằng 0.

## Kiểm tra lại

Đặt dữ liệu trong `data/` ở gốc dự án, gồm chín tệp Parquet theo [danh sách tải](download_manifest.json), `taxi+_zone_lookup.csv` và năm thành phần `taxi_zones/taxi_zones.*`. Đường dẫn `dataset` trong các bảng lịch sử được quy về `data` khi đọc. Chạy từ thư mục gốc.

```powershell
python profiling/download_sources.py
python profiling/verify_sources.py --hash-only
docker compose exec -T mage python /lab/profiling/verify_sources.py
```

Lệnh đầu tải tệp chuyến, danh mục và ranh giới còn thiếu. Chương trình giữ nguyên tệp đã có và dừng nếu SHA-256 khác bản khảo sát. Lệnh thứ hai kiểm tra kích thước và SHA-256 của 15 tệp, dùng thư viện chuẩn Python. Có thể tải riêng dữ liệu trình diễn bằng `python profiling/download_sources.py --demo`.

Lệnh cuối chạy trong dịch vụ Mage đang hoạt động, đọc `/inputs` bằng Fastparquet. Chương trình kiểm tra thêm số dòng, số nhóm dòng, tên cột và kiểu lưu trữ vật lý của các cột có kiểu xác định. Sau đó chương trình chỉ đọc hai cột theo từng nhóm dòng để đếm lại số chuyến có tổng tiền âm và số chuyến có quãng đường bằng 0 trong từng tệp. Kết quả phải khớp [bảng đối soát](tables/verification.csv).

Bộ kiểm tra này chỉ đọc dữ liệu. Xem [kết quả nạp 36 tháng](../docs/verification.md) để đối chiếu kho đầy đủ.
