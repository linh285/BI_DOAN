# NYC Yellow Taxi · Báo cáo điều hành

Mở **NYC_Taxi.pbix** trong Power BI Desktop. Năm trang và dữ liệu tổng hợp đã lưu trong tệp. Xem biểu đồ, chọn bộ lọc và tra bảng trực tiếp, kể cả khi Docker đã tắt. **NYC_Taxi.pdf** là bản xuất từ Power BI Desktop ở bộ lọc mặc định.

## Chọn trang theo mục đích

| Trang | Nội dung và cách kiểm tra | Yêu cầu |
| --- | --- | --- |
| 01 · Tổng quan | Lọc năm, tháng và ngày. Ngày 16/05/2024 có 143.801 chuyến và 159.770 lượt khách ghi nhận. Bảng tháng tách riêng tổng dương, dòng âm và doanh thu ròng. | B1, B8 |
| 02 · Thị trường | Chọn quận để xem doanh thu theo giờ và theo hãng. Chuyển Kỳ sang 05/2018 để so CMT với VTS. Dùng chung bộ lọc ngày và giờ cho cả hai hãng. | B2, B6, A5b |
| 03 · Điều phối | Chọn Queens để xem từng luồng, thử chọn 5, 10, 15, 20 hoặc 50 tuyến. Chọn Liên vùng để bỏ các chuyến có hai đầu cùng vùng. | B4, B6, B7, A5a |
| 04 · Hành khách | So các phương thức theo quận và tháng. Chọn 1 khách, giá chuẩn, từ 1 đến dưới 3 dặm để đối chiếu 41.432.669 chuyến. | B3, B5, A1 |
| 05 · Tăng trưởng | Chọn hai tháng liền kề, cùng kỳ, hai năm liên tiếp hoặc hai thứ Tư. Mặc định so tháng 6 với tháng 5/2025. So tác động của số chuyến với phần do thay đổi mức thu. | A2, A3, A4 |

Bộ lọc độc lập theo trang. Bỏ lựa chọn cũ ở các ô liên quan trước khi chuyển kỳ. Ví dụ, bỏ lọc năm, tháng, ngày và hãng trước khi chọn 05/2018 ở trang Thị trường. Bảng dài có thể cuộn. Chọn một điểm hoặc cột để xem chi tiết trong trang, chọn lại để hủy. Các bộ lọc và xếp hạng hoạt động trong Power BI Desktop.

## Phạm vi và cách tính

Kho PostgreSQL 16 lưu 128.202.548 dòng từ 36 tệp nguyên tháng, từ 01/2023 đến 12/2025. Trong ba năm có 128.202.401 lượt đón với tổng tiền có dấu 3.547.312.744,24 USD và 128.201.639 lượt trả. Có 147 lượt đón và 909 lượt trả ngoài kỳ. Ngày đón quyết định phạm vi doanh thu. Số khách là tổng số được khai báo trên 111.189.919 chuyến.

Trang Thị trường bổ sung 9.224.470 lượt đón đúng tháng từ tệp 05/2018 để đối chiếu CMT với VTS. Nguồn lịch sử và ba năm 2023–2025 có bộ chọn kỳ riêng. Chỉ kỳ lịch sử dùng nhãn VTS cho mã 2. Trong ba năm chính, nhãn hãng lấy theo phiên bản trong dim_vendor của tệp nguồn, kể cả khi ngày đón nằm ở năm khác. Bảng quận theo tháng có năm cột cho năm quận NYC. Tổng trang tính cả EWR và các mã đặc biệt nếu chưa lọc quận.

Hai bản đồ dùng chung thang màu với các mốc 1 nghìn, 10 nghìn, 50 nghìn, 200 nghìn, 1 triệu và 3 triệu lượt. Các thước đo DAX tạo ảnh SVG theo ngữ cảnh lọc từ ranh giới đã giản lược của 263 vùng. Mã 264 và 265 vẫn có trong bảng vùng. Giờ và thứ áp dụng cho luồng đón, trả. Xếp hạng dùng tháng đón và vùng đi, có 126.771.512 chuyến đủ hai đầu, giữ riêng từng chiều. Khi bằng lượt, mã tuyến quyết định thứ tự chọn.

Trên trang Hành khách, tỷ lệ boa là trung bình của từng tỷ số boa/cước cho các chuyến thẻ có cước dương, tổng dương và boa không âm. Cột từ 1 USD giúp phát hiện ảnh hưởng của cước quá nhỏ. Tốc độ là trung bình trên các dòng đủ điều kiện trong DDS. Cả hai chỉ tiêu đều tính lại từ tổng và số quan sát sau khi lọc.

Trang Tăng trưởng có 35 cặp tháng liền kề, 24 cặp cùng kỳ, hai cặp năm liên tiếp và một cặp ngày. Mỗi lựa chọn tách biến động thành hai phần. Phần sản lượng bằng chênh lệch số chuyến nhân mức thu kỳ gốc. Phần mức thu bằng số chuyến kỳ sau nhân chênh lệch USD/chuyến. Bảng khoản tiền tách tiếp phần mức thu thành cước, boa và phần còn lại. Phép phân rã theo số ngày giải thích cùng một khoản biến động, cần đọc riêng. Giữ độ chính xác khi chia trước khi làm tròn kết quả hiển thị.

## Đối soát

Sau khi lưu, nhóm mở lại PBIX khi thư mục CSV tạm đã được chuyển khỏi đường dẫn nạp. Cả 36 dòng trong bảng Đối soát kết quả tháng đều khớp với `event_controls.csv` về lượt đón, lượt khách, tỷ lệ có số khách và tổng tiền ròng. Ở từng tháng, tổng dương cộng khoản âm bằng thu ròng đến từng cent.

| Thao tác kiểm tra trong Desktop | Kết quả |
| --- | --- |
| Tổng quan · Chọn 2025 | 48.722.578 chuyến, 1.311.065.926,59 USD |
| Thị trường · Chọn 05/2018 | 9.224.470 chuyến, 155.085.823,90 USD gồm CMT, VTS và mã 4 |
| Điều phối · Chọn 5 tuyến rồi chọn Liên vùng | Tuyến 161 → 237 từ hạng 5 lên hạng 3 với 396.382 lượt |
| Hành khách · Chọn 1 khách, từ 1 đến dưới 3 dặm, giá chuẩn | 41.432.669 chuyến, 20,74 USD mỗi lượt, 9,06 dặm/giờ |
| Tăng trưởng · Chọn cùng kỳ tháng 5/2023 và 5/2024 | Doanh thu tăng 3.896.470,46 USD, số chuyến tăng 5,98%, mức thu mỗi lượt giảm 2,03% |

Chạy từ thư mục gốc với Python 3.10 trở lên.

```powershell
python powerbi/check_release.py --pbix
```

Chương trình kiểm tra danh sách trang, 63 đối tượng Power BI, 22 bộ lọc và các trường gắn vào từng trang trong cả PBIX và PBIT. Chương trình cũng xác nhận PBIX có mô hình nhập và mở ở trang Tổng quan. Mô hình có 12 bảng, 74 thước đo và 4 quan hệ. Phần đối soát giải nén các bảng tổng hợp từ PBIT để so lượt đón, trả, doanh thu, các trường hợp lọc, tuyến đầu bảng và 62 cặp kỳ với số đối chứng. Tệp `event_controls.csv` lấy từ lượt đọc độc lập 36 tệp Parquet bằng `mage/source_controls.py`. Mỗi tháng ghi số lượt theo hai đầu, tổng khách khai báo, số chuyến biết số khách và tổng thu theo ngày đón tính bằng cent. Dòng Outside chứa phần nằm ngoài khoảng lịch. Xem thêm mục 8 trong báo cáo.

## Tạo lại PBIX từ bộ số liệu đã nộp

`NYC.pbit` lưu các bảng tổng hợp trong biểu thức Power Query. Từ thư mục gốc, chạy `python powerbi/prepare_desktop.py`. Lệnh tạo `powerbi/.runtime/NYC_Desktop.pbit` và tách ba bảng lớn `Companies`, `Flow`, `Routes` thành CSV trong `powerbi/.runtime/import/`. Các bảng còn lại và toàn bộ công thức DAX nằm trong mẫu. Cách nhập này giảm dung lượng biểu thức mà Power Query xử lý khi mở mẫu.

Trong Power BI Desktop chọn File → Import → Power BI template, mở `NYC_Desktop.pbit`, chờ nhập xong và lưu thành `NYC_Taxi.pbix`. Nếu Desktop báo bảng chưa có dữ liệu sau lần mở mẫu, chọn Home → Refresh ngay trong báo cáo. Kiểm tra trang Tổng quan có 128.202.401 chuyến trước khi lưu.

Chỉ dùng Refresh khi ba tệp CSV có mặt tại đường dẫn tạo mẫu. Khi chuyển máy, có thể xem ngay PBIX. Muốn nạp lại trên máy mới, chạy lệnh tạo mẫu trên máy đó và nhập lại để nhận đường dẫn mới.

## Tổng hợp lại từ kho

Bước chạy `dashboard.py` tạo lại `NYC.pbip`, `NYC.Report/` và `NYC.SemanticModel/` từ mã nguồn và các bảng tổng hợp. Để dựng lại cần PostgreSQL của dự án với 36 tháng đã nạp, ảnh Docker Mage, tệp Parquet 05/2018 trong data/, Python, Pillow, jsonschema và phông Segoe UI của Windows. Giữ `NYC.pbit` để tái sử dụng thiết lập mẫu. Khi thay đổi số trang, bảng hoặc số biểu đồ, sao lưu hai thư mục dự án sinh tự động ra ngoài đường dẫn đích trước khi dựng lại.

Thực hiện trên bản sao của thư mục dự án vì bước dựng ghi lại các tệp mô hình và mẫu. Đặt tên dự án Compose trùng với kho đầy đủ đang chạy. Các lệnh dưới đây dùng `yellow_full` theo [hướng dẫn cài đặt](../README.md) và Python 3.13. Đóng cửa sổ PowerShell này sau khi hoàn tất để các lệnh sau không dùng nhầm kho.

```powershell
$env:COMPOSE_PROJECT_NAME = 'yellow_full'
docker compose ps
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r powerbi\requirements.txt
.\.venv\Scripts\python.exe powerbi/extract.py
.\.venv\Scripts\python.exe powerbi/history.py
.\.venv\Scripts\python.exe powerbi/dashboard.py
.\.venv\Scripts\python.exe powerbi/validate.py
.\.venv\Scripts\python.exe powerbi/prepare_desktop.py
```

Trước khi xuất, `full_months.sql` kiểm tra đủ 36 tháng nguyên tệp từ 01/2023 đến 12/2025. Các truy vấn đọc chuyến bằng quyền `bi_reader` và giới hạn theo `source_month` trước khi tổng hợp theo thời điểm đón, trả. Ví dụ, một chuyến đón ngày 31/12/2025 trong tệp 01/2026 nằm ngoài tập 36 tệp. Tệp 05/2018 được xử lý riêng bởi `history.py`.

Chạy khi ETL đã kết thúc. `extract.py` ghi các bảng vào thư mục tạm và chỉ thay CSV trong `.runtime` sau khi tất cả truy vấn được chọn thành công. Có thể chạy riêng bằng `python powerbi/extract.py Fare Activity`. Lần đầu xác thực cần mạng để tải lược đồ Microsoft. Khi thay kỳ báo cáo, cập nhật bộ kiểm tra, điều kiện tháng nguồn trong SQL, danh sách tháng, cặp so sánh và số liệu đối chứng.

Sau khi lưu PBIX ở trang Tổng quan, chọn File → Export → Export to PDF. Lưu vào `powerbi/NYC_Taxi.pdf` rồi chạy `report/build_report.ps1` để cập nhật bản LaTeX.
