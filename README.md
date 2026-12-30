# NYC Yellow Taxi · Nhóm 1

[Đọc báo cáo](main.pdf) · [Tải Power BI](powerbi/NYC_Taxi.pbix) · [Xem 5 trang PDF](powerbi/NYC_Taxi.pdf) · [Vận hành và phục hồi](docs/operations.md)

Đồ án phân tích nhu cầu đi lại, hành vi hành khách và doanh thu taxi vàng tại New York từ 01/2023 đến 12/2025. Có thể xem toàn bộ kết quả ngay sau khi giải nén. Để kiểm tra quá trình tạo kho, nên chạy ba tháng mẫu trước.

| Mục đích | Thực hiện | Kết quả mong đợi |
|---|---|---|
| Xem và lọc 13 câu phân tích | Mục 1 và 12 | Năm trang tương tác trong PBIX, dùng được khi Docker tắt |
| Chạy thử ETL từ đầu | Mục 1–8, sau đó mục 10 | Ba tháng mẫu, 60.000 dòng, tổng ròng 1.651.437,26 USD |
| Trình bày trên lớp | Làm đến mục 5, sau đó chia lượt nạp theo mục 6 | Nạp sẵn hai tháng, trình diễn tháng 05/2025 |
| Dựng lại kho đầy đủ | Mục 1–4, sau đó mục 11 | 36 phân vùng có dữ liệu, 128.202.548 dòng |

## 1. Tải và mở dự án

Nếu đã cài Git, mở PowerShell ở thư mục muốn lưu dự án và chạy hai lệnh sau.

```powershell
git clone https://github.com/linh285/BI_DOAN.git
Set-Location BI_DOAN
```

Nếu tải ZIP từ GitHub, thực hiện các bước sau.

1. Chọn **Code → Download ZIP**. Trong File Explorer, nhấp phải tệp ZIP → **Extract All**. Chọn một thư mục mới, ví dụ `C:\BI\Taxi`.
2. Mở thư mục có cùng lúc `README.md`, `main.pdf`, `configure.py` và `docker-compose.yml`. Gõ `powershell` vào thanh địa chỉ của File Explorer rồi nhấn Enter. Đây là **thư mục gốc** cho mọi lệnh bên dưới.
3. Chạy lần lượt từng dòng. Khi có lỗi, dừng ở bước đó và xem mục 14. Mỗi khối nhiều dòng có ngoặc nhọn được dán nguyên khối.

```powershell
Get-Location
Test-Path .\docker-compose.yml
Test-Path .\configure.py
Test-Path .\powerbi\NYC_Taxi.pbix
```

Cả ba phép thử trả về `True`. Nếu chỉ cần xem kết quả, mở [main.pdf](main.pdf) và [NYC_Taxi.pdf](powerbi/NYC_Taxi.pdf) bằng trình đọc PDF, hoặc cài Power BI Desktop theo mục 12 để lọc trực tiếp.

## 2. Luồng dữ liệu và cấu trúc thư mục

```text
Parquet + CSV + Shapefile
        ↓  Mage và Python đọc, chuẩn hóa và nạp theo lô
PostgreSQL · staging
        ↓  dbt dựng chiều, bảng chuyến và kiểm thử
PostgreSQL · dds · 6 dimension và fact_yellow_trip theo tháng
        ↓  SQL tổng hợp theo từng mục đích phân tích
Power BI · mô hình Import, 74 measure DAX, 5 trang
```

`audit` lưu phiên bản tệp, lượt chạy, quy tắc, kết quả kiểm tra, sự kiện và dòng bị cách ly. Mỗi lần công bố thay một phân vùng theo tháng của **tệp nguồn**. Báo cáo đếm lượt đón theo **thời điểm đón**. Vì 147 dòng có ngày đón ngoài ba năm nên Power BI hiển thị 128.202.401 lượt đón trong kỳ.

| Thư mục | Tệp cần mở |
|---|---|
| [data/](data/) và [profiling/](profiling/README.md) | Nơi tải dữ liệu, danh mục SHA-256, từ điển cột và thống kê dị thường |
| [database/](database/) | `init/bootstrap.sql` gọi các script 01–07. `tests/` chứa truy vấn đối soát và thử lỗi |
| [mage/](mage/) | Dockerfile, thư viện, pipeline, tám block, chương trình lấy mẫu và lệnh chạy |
| [dbt/](dbt/) | Seeds, mô hình staging, intermediate, marts và tests |
| [docs/](docs/) | [ERD](docs/erd.md), [ánh xạ cột](docs/source_to_target.csv), bằng chứng và [vận hành](docs/operations.md) |
| [powerbi/](powerbi/README.md) | PBIX, PDF, mẫu PBIT, mã mô hình, SQL và ảnh từng trang |
| [report/](report/README.md) | Nguồn LaTeX, hướng dẫn biên dịch và truy vấn đối soát báo cáo |

## 3. Cài đặt trên Windows

**Máy chạy ETL.** Dùng Windows 10/11 x64 được Docker Desktop hỗ trợ, bật ảo hóa CPU. Nên có từ 4 luồng CPU, RAM 8 GB cho kho mẫu, 16 GB nếu chạy cả Power BI và Docker. Với RAM 8 GB, kết thúc ETL và dừng các dịch vụ ở mục 13 trước khi mở PBIX.

**Dung lượng dự trù.** Dành khoảng 15–20 GB cho lần chạy mẫu hoặc 50–60 GB cho kho đầy đủ, cộng khoảng trống dự phòng. Đây là mức dự trù để tải image, tệp nguồn, lưu dữ liệu tạm và tạo chỉ mục. Riêng PostgreSQL ở [lần nạp đầy đủ](docs/verification.md) đã dùng khoảng 26,55 GB. Xem cả ổ giải nén và ổ chứa đĩa ảo trong Docker Desktop → Settings → Resources → Advanced.

### Python trên máy

Cài [Python cho Windows](https://www.python.org/downloads/windows/) từ 3.10 trở lên. Phiên bản dùng để kiểm tra gói là 3.13 x64. Nếu dùng Python Install Manager, có thể cài bằng `py install 3.13`. Với bộ cài truyền thống, chọn **Add Python to PATH**. Mở lại PowerShell tại thư mục gốc.

```powershell
python --version
```

Nếu máy dùng launcher, kiểm tra `py -3.13 --version` rồi thay `python` ở **đầu lệnh trên Windows** bằng `py -3.13`. Giữ nguyên `python` bên trong lệnh Docker.

### WSL 2 và Docker Desktop

1. Nếu chưa có [WSL 2](https://learn.microsoft.com/en-us/windows/wsl/install), mở PowerShell bằng **Run as administrator**, chạy `wsl --install`, khởi động lại máy và hoàn tất bước tạo người dùng Linux nếu được hỏi.
2. Chạy `wsl --update` rồi `wsl --version`. Dùng WSL từ 2.1.5 trở lên.
3. Cài [Docker Desktop cho Windows](https://docs.docker.com/desktop/setup/install/windows-install/), chọn backend WSL 2 và Linux containers. Mở Docker Desktop, chờ engine chạy. Trở về PowerShell thông thường tại thư mục gốc.

```powershell
docker info --format '{{.OSType}}'
docker compose version
docker compose ls -a
Get-PSDrive -PSProvider FileSystem
```

Lệnh đầu cần trả về `linux`, lệnh thứ hai hiển thị phiên bản Compose. Nếu đã có dự án tên `yellow_demo` hoặc `yellow_full`, đối chiếu đường dẫn cấu hình trước khi chạy. Hai bản giải nén dùng cùng tên Compose có thể dùng chung volume.

### Thư viện cần cài

| Tác vụ | Môi trường |
|---|---|
| Cấu hình, tải tệp, kiểm tra bằng chứng, mở mẫu Power BI | Python trên Windows dùng thư viện chuẩn. Bỏ qua bước `pip install` |
| Chạy ETL | [Dockerfile](mage/Dockerfile) dùng image Mage AI 0.9.78 và tự cài [mage/requirements.txt](mage/requirements.txt), gồm Fastparquet, PyShp, Shapely, pyproj, dbt-postgres và psycopg2. PostgreSQL 16 có sẵn trong dịch vụ `db` |
| Dựng lại mô hình và đồ họa Power BI từ kho | [powerbi/requirements.txt](powerbi/requirements.txt) cài Pillow và jsonschema vào môi trường ảo theo mục 12 |

## 4. Tạo cấu hình cá nhân

Mở cửa sổ PowerShell mới tại thư mục gốc. Kiểm tra cổng trước khi khởi động dịch vụ.

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in 55436,6789 }
python configure.py
Test-Path .\.env
docker compose -p yellow_demo config --quiet
```

- Nếu lệnh đầu hiện dòng đang lắng nghe, chọn cổng trống khác. Ví dụ, thêm `DB_PORT=55437` và `MAGE_PORT=6790` vào `.env` bằng Notepad trước lần khởi động đầu, lưu và chạy lại lệnh kiểm tra Compose. Dùng các cổng mới khi kết nối từ Windows.
- `configure.py` tạo `.env` nếu tệp chưa tồn tại. `Test-Path` trả về `True`. Lệnh `config --quiet` thành công khi kết thúc mà không báo lỗi. [.env.example](.env.example) chỉ liệt kê các biến. Các ô mật khẩu trong đó đang trống.
- Khi cần đăng nhập, mở `.env` riêng trên máy bằng `notepad .env`. `DEFAULT_OWNER_EMAIL` và `DEFAULT_OWNER_PASSWORD` dùng cho Mage khởi tạo mới. `ETL_PASSWORD`, `BI_PASSWORD` và `POSTGRES_PASSWORD` lần lượt thuộc `etl_runner`, `bi_reader` và `postgres`. Giữ kín tệp này và giữ lại cùng hai volume. Chạy lại `configure.py` sẽ giữ nguyên các giá trị cũ.

## 5. Tải nguồn và khởi động kho mẫu

Lần đầu cần Internet để tải dữ liệu TLC, image Docker và các thư viện. Gói ZIP chứa danh mục kiểm tra thay cho các tệp Parquet dung lượng lớn.

```powershell
python profiling/download_sources.py --demo
docker compose -p yellow_demo up -d --build
docker compose -p yellow_demo ps
```

Trình tải lấy **ba tệp nguyên tháng** 01/2023, 12/2024, 05/2025 cùng CSV và bộ Shapefile vùng vào `data/`. Mỗi tệp được đối chiếu SHA-256. Chạy lại sẽ dùng lại các tệp khớp. Bước lấy mẫu diễn ra sau khi Docker khởi động.

Chạy lại lệnh `ps` cho đến khi cả `db` và `mage` đều báo **healthy**. Lần đầu tạo volume `database`, PostgreSQL tự chạy [bootstrap.sql](database/init/bootstrap.sql). Volume `runtime` lưu mẫu, bản lưu tệp, lịch sử Mage và kết quả dbt. Hai thư mục `data/` và `dbt/` được gắn ở chế độ chỉ đọc cho Mage.

## 6. Chạy ba tháng qua Mage

Trên kho mới, tạo mẫu **một lần**. Mỗi tệp được chọn 20.000 dòng cách đều, lưu trong `/runtime/samples` ở container. Lệnh thứ hai gửi từng tháng vào pipeline `yellow_taxi_etl` và chờ kết quả trước khi gửi tháng tiếp.

```powershell
docker compose -p yellow_demo exec -T mage python sample.py 2023-01 2024-12 2025-05
docker compose -p yellow_demo exec -T mage python run.py --sample 2023-01 2024-12 2025-05
```

Mỗi tháng mới cần có dòng kết quả gồm tháng, `run_id` của PostgreSQL, `Success` và mã `Mage run`. ID trên hai hệ thống có thể khác nhau. Nếu bị ngắt, chuyển đến mục 10 trước khi gửi lại. K8 gắn phân vùng khi công bố từng tháng. Kho mẫu mới có ba phân vùng sau khi hoàn tất.

**Khi trình bày trên lớp**, giữ bước tạo mẫu và tách lệnh `run.py` thành hai lượt. Nạp trước `--sample 2023-01 2024-12`. Đến buổi trình bày, chạy `docker compose -p yellow_demo exec -T mage python run.py --sample 2025-05` để theo dõi đủ tám block ở mục 7.

## 7. Theo dõi tám block trong Mage

1. Mở [http://localhost:6789](http://localhost:6789). Nếu hiện **Sign in**, nhập email và mật khẩu Mage trong `.env` ở mục 4. Với volume đã dùng trước đó, đăng nhập bằng tài khoản đã tạo trên volume đó.
2. Chọn **Pipelines → yellow_taxi_etl → Pipeline runs**. Mở lượt có mã `Mage run` vừa in. Chọn từng block và xem **Logs**. Khi đã dùng `run.py`, tránh bấm chạy thêm từ giao diện.
3. Nếu muốn khởi chạy bằng giao diện thay cho `run.py`, trước tiên tạo mẫu ở mục 6. Chạy một lần với biến `{"month":"2023-01","sample":true}`. Chờ kết thúc, kiểm tra audit rồi đổi `month` cho tháng tiếp theo. Lệnh PowerShell ở mục 6 chạy qua cùng bộ điều phối Mage và dùng được khi chưa đăng nhập trình duyệt.

| Thứ tự | Mở tệp | Công việc |
|---|---|---|
| Khởi tạo | [Compose](docker-compose.yml) · [SQL](database/init/bootstrap.sql) | Tạo tài khoản, Staging, DDS với bảng fact phân vùng theo tháng và sáu bảng audit. |
| K1 | [start_run](mage/data_loaders/start_run.py) | Ghi lượt chạy, lấy tệp tháng, đăng ký ba nguồn, lưu bộ quy tắc và kiểm tra nạp trùng. |
| K2 | [stage_references](mage/transformers/stage_references.py) | Đọc CSV và Shapefile, đổi tọa độ 2263 → 4326, nạp ba [seed](dbt/seeds/). |
| K3 | [stage_trips](mage/transformers/stage_trips.py) | Kiểm tra cột và kiểu theo [schema YAML](mage/config/yellow_trip_schema.yml), chuẩn hóa và dùng COPY theo lô tối đa 16.384 dòng. |
| K4 | [validate_inputs](mage/transformers/validate_inputs.py) · [quy tắc](database/init/05_quality.sql) | Kiểm tra mã, giá trị và vùng. Lưu dòng bị chặn để tra nguyên nhân. |
| K5 | [build_dimensions](mage/transformers/build_dimensions.py) · [6 chiều](dbt/models/marts/dimensions/) | Giữ khóa cũ, dựng lịch, giờ, hãng, thanh toán, biểu giá và vùng. |
| K6 | [build_fact](mage/transformers/build_fact.py) · [fact_yellow_trip](dbt/models/marts/facts/fact_yellow_trip.sql) | Tra khóa, nhận diện giao dịch đối ứng, tính cờ và tạo bảng chờ của tháng. |
| K7 | [test_candidate](mage/transformers/test_candidate.py) · [dbt tests](dbt/tests/) | Đối chiếu khóa, số dòng và tiền. Ghi kết quả 25 kiểm thử dbt và các quy tắc chất lượng. |
| K8 | [publish_month](mage/data_exporters/publish_month.py) · [SQL đổi phân vùng](database/init/06_publication.sql) | Cập nhật vùng và gắn phân vùng mới hoặc thay phân vùng cũ trong cùng giao dịch. Xác minh trước khi ghi Success. |

- [Sơ đồ Mage](mage/pipelines/yellow_taxi_etl/metadata.yaml) khai báo thứ tự. [Tiện ích dùng chung](mage/utils/) quản lý tệp, giao dịch, audit và gọi dbt.
- [Mô hình dbt](dbt/models/) gồm staging, intermediate và marts. PostgreSQL giữ các ràng buộc vật lý. dbt nạp năm chiều có khóa ổn định, còn vùng và bảng chuyến được công bố cùng nhau ở K8.

## 8. Kiểm tra kết quả trong PostgreSQL

Chạy hai lệnh tại thư mục gốc sau khi nạp đủ ba tháng. `psql` có sẵn trong container `db`.

```powershell
docker compose -p yellow_demo exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/report.sql
docker compose -p yellow_demo exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/verify.sql
```

[report.sql](database/tests/report.sql) liệt kê lịch sử, số dòng và tiền từng tháng, kết quả quy tắc, sự kiện kiểm thử, vùng và quyền đọc. [verify.sql](database/tests/verify.sql) dừng nếu vi phạm điều kiện. Khi đạt, dòng thông báo có nội dung `PASS: PostgreSQL 16, month coverage, zones and BI access`.

| Tháng nguồn | Dòng trong DDS | Thu ròng (USD) | dbt đạt | Quy tắc đã kiểm | Reject |
|---|---:|---:|---:|---:|---:|
| 01/2023 | 20.000 | 541.908,32 | 25 | 10 | 0 |
| 12/2024 | 20.000 | 570.693,35 | 25 | 10 | 0 |
| 05/2025 | 20.000 | 538.835,59 | 25 | 10 | 0 |
| **Tổng** | **60.000** | **1.651.437,26** | **75** | **30** | **0** |

Đối chiếu thêm [kết quả mẫu](docs/sample_results.md). Có 265 mã vùng, trong đó 263 vùng có đa giác. Mã 264 và 265 vẫn được giữ để thống kê. Lượt nạp mới đã công bố cần có `Success` và các sự kiện `tested`, `publish`, `verified`. Nếu chỉ thấy `Completed` trong Mage, kiểm tra tiếp PostgreSQL.

### Xem dữ liệu bằng giao diện SQL

Có thể cài [pgAdmin 4](https://www.pgadmin.org/download/pgadmin-4-windows/) hoặc [DBeaver](https://dbeaver.io/download/). Trong pgAdmin chọn **Register → Server**, đặt tên `Taxi demo` và mở **Connection**. Trong DBeaver chọn **New Database Connection → PostgreSQL**.

| Trường | Giá trị từ Windows |
|---|---|
| Host / Port | `127.0.0.1` và `55436` hoặc `DB_PORT` đã chọn |
| Database / Maintenance database | `yellow` |
| Username / Password để đọc báo cáo | `bi_reader` và giá trị `BI_PASSWORD` trong `.env` |
| Username / Password để kiểm tra audit | `etl_runner` và giá trị `ETL_PASSWORD` trong `.env` |

Chọn **Save** hoặc **Test Connection → Finish**. Mở **Query Tool** hoặc **SQL Editor** trên `yellow`. Dùng `bi_reader` cho truy vấn sau. Tài khoản này được đọc view và sáu dimension. Địa chỉ `db:5432` trong cấu hình của Mage chỉ dùng giữa các container.

```sql
SELECT source_month, count(*) AS trips, sum(net_trip_revenue) AS net_usd
FROM dds.v_yellow_trip
GROUP BY source_month
ORDER BY source_month;
```

## 9. Kiểm tra độc lập và khảo sát dữ liệu

Ngay sau giải nén, có thể kiểm tra bằng chứng đã lưu của 36 tháng và cấu trúc tệp Power BI. Hai lệnh này chạy ngoại tuyến bằng Python, kể cả khi PostgreSQL đang tắt.

```powershell
python docs/verify_evidence.py
python powerbi/check_release.py --pbix
```

Để kiểm tra lại [khảo sát nguồn](profiling/README.md), chạy thêm ba lệnh sau. Bộ khảo sát gồm chín tệp chuyến, một CSV và năm thành phần Shapefile. Lệnh cuối cần dịch vụ Mage của kho mẫu đang chạy. Nó đọc lại cấu trúc, số dòng, số chuyến có tổng tiền âm và quãng đường bằng 0 để so với thống kê ban đầu.

```powershell
python profiling/download_sources.py
python profiling/verify_sources.py --hash-only
docker compose -p yellow_demo exec -T mage python /lab/profiling/verify_sources.py
```

## 10. Chạy lại, thử lỗi và phục hồi

**Kiểm tra nạp trùng.** Sau mục 8, giữ nguyên tệp mẫu và thực hiện lại tháng 05/2025.

```powershell
docker compose -p yellow_demo exec -T mage python run.py --sample 2025-05
docker compose -p yellow_demo exec -T db psql -X -U etl_runner -d yellow -f /database/tests/report.sql
```

Khi tệp, mã xử lý, bộ quy tắc và dữ liệu đã công bố vẫn khớp, K1 ghi `Skipped`. Lịch sử có thêm một lượt, DDS vẫn có 60.000 dòng. Xem lượt `Success` gần nhất của tháng đó để tra K2–K8.

**Thử lỗi có hoàn tác.** Chỉ chạy khi kho mẫu đã đạt mục 8 và không còn lượt chờ hoặc đang chạy. Kiểm tra đúng dự án `yellow_demo` và ba tháng mẫu, mỗi tháng 20.000 dòng. Chạy lần lượt hai lệnh sau.

```powershell
docker compose -p yellow_demo exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/rollback.sql
docker compose -p yellow_demo exec -T mage python tests/test_failures.py
```

Mong đợi sáu `PASS` và `ROLLBACK` ở SQL, bốn test và `OK` ở Python. Chạy lại mục 8 để đối chiếu.

**Khi bị ngắt.** Đợi Docker hoạt động và cả hai dịch vụ healthy. Xem hàng đợi trong Mage, kể cả khi PostgreSQL chưa có lượt mới. Dùng lệnh dưới đây để tra các lượt gần nhất.

```powershell
docker compose -p yellow_demo exec -T db psql -X -U etl_runner -d yellow -c "SELECT run_id, source_month, status, trip_file_id FROM audit.etl_run ORDER BY run_id DESC LIMIT 10"
```

| Trạng thái trong `audit.etl_run` | Cách xử lý |
|---|---|
| `Success` hoặc `Skipped` | Kiểm tra số liệu đã lưu. Tiếp tục các tháng còn thiếu |
| `Failed` | Đọc Logs và `audit.event_log`. Lỗi COPY hoàn tác phần nạp. Nếu K4 chặn dữ liệu, xem `audit.quarantine`. Nếu dbt lỗi, xem test tại K7. Xử lý nguyên nhân rồi gửi lại đúng tháng |
| `Running` | Chờ nếu worker còn chạy. Khi đã xác nhận worker dừng hẳn, [phục hồi lượt đã đăng ký tệp](docs/operations.md#phục-hồi-kho-mẫu). Nếu `trip_file_id` còn NULL, xem [phục hồi K1](docs/operations.md#k1-dừng-trước-khi-đăng-ký-tệp) |
| `Published` | Phân vùng đã đổi nhưng còn bước xác minh. Sau khi chắc chắn worker cũ đã dừng, [phục hồi kho mẫu](docs/operations.md#phục-hồi-kho-mẫu) để kiểm tra lại phân vùng, mã tệp, số dòng và tiền trước khi quyết định chạy tiếp |

Dùng **run_id của PostgreSQL** khi phục hồi. Nếu kết quả sau công bố bị lệch, quy trình phục hồi đổi lại phân vùng cũ và dữ liệu vùng. Xem [hướng dẫn vận hành](docs/operations.md) khi cần phục hồi kho đầy đủ, xuất dòng lỗi hoặc thay đổi ngưỡng. Không chạy hai lượt đồng thời vì các tháng dùng chung Staging và bảng làm việc.

## 11. Dựng kho đầy đủ 36 tháng trên volume riêng

Phạm vi 01/2023–12/2025 dùng để tái lập báo cáo. Để nạp các tháng sau đó, xem [cách bật lịch Mage và tải tệp tự động](docs/operations.md#nạp-tháng-mới). Mặc định `TLC_START_MONTH` để trống nên kho mẫu và kho báo cáo giữ nguyên khi mở Docker.

Bỏ qua mục này nếu chỉ xem dashboard hoặc kiểm tra kho mẫu. Đây là lần nạp dài, [lần chạy đã lưu](docs/verification.md) có tổng thời gian theo audit khoảng 9 giờ 33 phút. Bằng chứng cũ ghi 7 block và 24 test dbt mỗi tháng. Phiên bản trong gói có 8 block và 25 test mỗi tháng, đã được kiểm tra trên kho mẫu.

1. Nếu vừa chạy kho mẫu, chờ hết tác vụ rồi chạy `docker compose -p yellow_demo stop` để nhường cổng. Nếu bắt đầu từ mục 4 trên máy mới, chuyển ngay sang bước 2.
2. Kiểm tra dung lượng ổ chứa Docker và ổ chứa `data/`. Dùng tên `yellow_full` cho cả quá trình. Hai dự án dùng chung tệp nguồn tại `data/`, mỗi dự án có volume cơ sở dữ liệu và runtime riêng.

```powershell
python profiling/download_sources.py --full
docker compose -p yellow_full config --quiet
docker compose -p yellow_full up -d --build
docker compose -p yellow_full ps
```

3. Chờ cả hai dịch vụ healthy. Thử nạp nguyên tháng đầu, xem kết quả `Success` và số liệu của tháng trước khi nạp tiếp. Chế độ `--full` đọc tệp gốc. Tệp 05/2018 dùng riêng cho so sánh CMT và VTS trong Power BI.

```powershell
docker compose -p yellow_full exec -T mage python run.py --full 2023-01
docker compose -p yellow_full exec -T db psql -X -U etl_runner -d yellow -f /database/tests/report.sql
```

4. Tạo danh sách 35 tháng còn lại rồi gửi cho Mage. Sau dòng tạo danh sách, `$months.Count` cần trả về `35`. Nếu có lỗi, chương trình dừng tại tháng đó. Sau khi xử lý theo mục 10 trên đúng dự án `yellow_full`, có thể gửi lại danh sách. Tháng đã khớp sẽ được bỏ qua.

```powershell
$months = foreach ($year in 2023..2025) {
    foreach ($month in 1..12) {
        if ($year -ne 2023 -or $month -ne 1) {
            '{0}-{1:00}' -f $year,$month
        }
    }
}
$months.Count
docker compose -p yellow_full exec -T mage python run.py --full @months
```

5. Kiểm tra đủ 36 tháng, đối soát phân vùng và tính số đối chứng độc lập từ Parquet.

```powershell
docker compose -p yellow_full exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/full_months.sql
docker compose -p yellow_full exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/backfill_controls.sql
docker compose -p yellow_full exec -T mage python source_controls.py /inputs
```

Cột `reconciled` phải đúng cho cả 36 tháng. Lệnh cuối lưu bảng đối chứng vào `/runtime/controls`. So sánh với [bằng chứng nạp kho](docs/evidence/) và [số liệu theo ngày sự kiện](powerbi/event_controls.csv).

| Phạm vi | Số dòng | Tổng ròng (USD) |
|---|---:|---:|
| 36 tệp đã nạp vào DDS | 128.202.548 | 3.547.319.306,22 |
| Ngày đón từ 01/01/2023 đến hết 31/12/2025 | 128.202.401 | 3.547.312.744,24 |

## 12. Mở và kiểm tra Power BI

Các tháng ETL nạp thêm từ 01/2026 nằm ngoài kỳ báo cáo. Khi dựng lại Power BI, đợi ETL kết thúc. Các truy vấn lọc 36 tháng theo `source_month` rồi tính chỉ tiêu theo ngày đón hoặc trả. Nếu một truy vấn lỗi, `extract.py` giữ nguyên các CSV cũ.

1. Cài [Power BI Desktop 64-bit](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). Chọn **File → Open → Browse** rồi mở [powerbi/NYC_Taxi.pbix](powerbi/NYC_Taxi.pbix).
2. Dùng dữ liệu Import đã lưu. **Không bấm Refresh trên PBIX khi chuyển máy** vì đường dẫn CSV của lần dựng trước thuộc máy đã tạo mẫu. PBIX vẫn thể hiện đủ ba năm khi kho mẫu chỉ có 60.000 dòng.
3. Mở **01 Tổng quan**, bỏ các lựa chọn cũ. Kiểm tra 128.202.401 lượt đón. Lọc năm 2024, tháng 5 và ngày 16 để xem 143.801 chuyến và 159.770 lượt khách ghi nhận. Xóa bộ lọc sau khi đối chiếu.

| Trang | Phép thử tiếp theo | Câu |
|---|---|---|
| 01 Tổng quan | Đối chiếu số chuyến, khách và tiền theo ngày | B1, B8 |
| 02 Thị trường | Chọn quận, xem giờ và hãng. Bỏ lọc trước khi chuyển kỳ 05/2018 để so CMT và VTS | B2, B6 đón, A5b |
| 03 Điều phối | Chọn Queens, thử Top 10 và Liên vùng để xem luồng đón, trả | B4, B6 trả, B7, A5a |
| 04 Hành khách | Chọn 1 khách, giá chuẩn, từ 1 đến dưới 3 dặm. Đối chiếu 41.432.669 chuyến | B3, B5, A1 |
| 05 Tăng trưởng | So tháng 06/2025 với 05/2025 rồi chuyển sang cùng kỳ và các cặp ngày | A2, A3, A4 |

[Hướng dẫn Power BI](powerbi/README.md) mô tả bộ lọc từng trang. Mục 8.7–8.8 trong [báo cáo](main.pdf) trình bày số liệu và nhận xét cho từng câu.

**Tạo lại đường dẫn trên máy mới.** Nếu cần Refresh từ dữ liệu tổng hợp kèm theo, chạy lệnh sau ở thư mục gốc. Lệnh tạo ba CSV và mẫu Desktop tại `powerbi/.runtime/`.

```powershell
python powerbi/prepare_desktop.py
```

Trong Desktop chọn **File → Import → Power BI template**, mở `powerbi/.runtime/NYC_Desktop.pbit`. Đợi tải xong rồi kiểm tra lại Tổng quan. Nếu cần, chọn Refresh trong bản vừa nhập và lưu thành PBIX tên mới. Giữ thư mục `.runtime/import/` tại vị trí cũ. Xem [hướng dẫn mẫu PBIT](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-templates).

**Dựng lại từ PostgreSQL.** Khi đã hoàn thành mục 11 và kho `yellow_full` đang chạy, làm theo phần **Tổng hợp lại từ kho** trong [powerbi/README.md](powerbi/README.md). Phần này tạo môi trường ảo, trích xuất SQL với quyền đọc, xử lý riêng tháng 05/2018, dựng mô hình và kiểm tra định nghĩa báo cáo. Nếu cần biên dịch lại PDF từ LaTeX, làm theo [report/README.md](report/README.md).

## 13. Dừng và mở lại

Khi không còn lượt chờ hoặc đang xử lý, dừng **đúng dự án**. Ví dụ với kho mẫu, chạy lệnh sau rồi có thể đóng Docker Desktop.

```powershell
docker compose -p yellow_demo stop
```

Lần sau, mở Docker Desktop, quay về đúng thư mục đã giải nén và chạy các lệnh sau.

```powershell
docker compose -p yellow_demo start db mage
docker compose -p yellow_demo ps
```

Đợi healthy rồi dùng mục 8 để xem lại dữ liệu. Với kho đầy đủ, thay `yellow_demo` bằng `yellow_full` trong lệnh dừng và mở lại. Chỉ mở một dự án nếu dùng chung cổng. Giữ nguyên `.env`, `data/` và hai volume. Việc dừng container vẫn giữ dữ liệu qua các lần chạy.

## 14. Xử lý sự cố cài đặt

| Dấu hiệu | Kiểm tra và cách xử lý |
|---|---|
| `python` không nhận lệnh hoặc mở Microsoft Store | Kiểm tra `py -3.13 --version`, mở lại PowerShell sau cài đặt, xem [hướng dẫn Python trên Windows](https://docs.python.org/3/using/windows.html) |
| `no configuration file provided` hoặc thiếu script | Trở về thư mục gốc, kiểm tra ba đường dẫn ở mục 1 |
| Không kết nối được Docker engine | Mở Docker Desktop, kiểm tra `wsl --status`, `docker info` và chế độ Linux containers. Chờ engine hoạt động trước khi chạy tiếp |
| `port is already allocated` | Kiểm tra `docker compose ls -a` và cổng theo mục 4. Đổi cổng trên máy nếu có ứng dụng khác đang dùng |
| Compose yêu cầu chạy `configure.py` | Kiểm tra `.env` tại thư mục gốc. Nếu lỡ sao chép mẫu trống trên máy mới, đổi tên bản trống rồi chạy lại `python configure.py`. Với volume đã có dữ liệu, dùng lại đúng tệp cấu hình ban đầu |
| Tải tệp bị gián đoạn hoặc SHA-256 khác | Kiểm tra mạng, dung lượng rồi chạy lại lệnh tải cùng chế độ. Khi SHA-256 khác, đối chiếu với [danh mục khảo sát](profiling/tables/01_source_inventory.csv) hoặc [đối chứng 36 tháng](docs/evidence/source_controls.csv) và dùng bản lưu khớp mã |
| `db` hoặc `mage` vẫn `unhealthy` | Xem `docker compose -p yellow_demo logs --tail 80 db mage`. Kiểm tra lỗi khởi tạo PostgreSQL trước, tiếp đến là kết nối của Mage |
| Mage yêu cầu đăng nhập hoặc báo sai mật khẩu | Dùng cặp `DEFAULT_OWNER_*` cho runtime khởi tạo mới. Runtime cũ giữ tài khoản cũ. Có thể chạy mục 6 và kiểm tra mục 8 từ PowerShell |
| Lệnh nạp bị ngắt hoặc `Unverified release` | Đối chiếu hàng đợi, trạng thái và sự kiện theo mục 10 trước khi gửi lại |
| Power BI báo thiếu CSV | Mở PBIX đã lưu để xem, hoặc tạo lại mẫu theo mục 12 nếu cần làm mới |
