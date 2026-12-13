# Kiểm thử UTH Smart Parking

> Đây là báo cáo đợt kiểm thử nền. Số lượng bài test và quyền bãi xe phản ánh cấu hình lúc chạy. Bản bàn giao hiện tại có ma trận riêng. [Báo cáo bàn giao hiện tại](docs/test-report.md)

Ngày 13/12/2026, giờ Việt Nam. Môi trường Windows, Odoo Community 19.0-20261203 và PostgreSQL 16.16. Bộ kiểm thử ORM dùng database `uth_parking_test`. Kiểm thử trình duyệt có ghi dữ liệu và kiểm thử đồng thời dùng Compose project `uth-parking-qa` tại cổng 8071. Database phục vụ cổng 8069 được kiểm tra bằng truy vấn chỉ đọc trước và sau cập nhật.

## Vấn đề phát hiện và xử lý

| Mức | Vấn đề trước khi sửa | Nguyên nhân và cách xử lý |
| --- | --- | --- |
| Cao | Quản trị viên có thể đổi mức phí mặc dù nghiệp vụ yêu cầu cố định | Chuyển bảng giá sang chỉ đọc, dùng 5.000 VNĐ cho vé mới tại backend và giữ số tiền đã lưu trên vé cũ |
| Trung bình | Tìm trên danh sách vé, xe hoặc giao dịch bằng biển có dấu phân cách có thể trả về rỗng | Sử dụng cùng quy tắc loại bỏ dấu cách, dấu chấm và dấu gạch nối khi tìm kiếm theo chuỗi |
| Trung bình | Vé đã hủy vẫn tăng thời gian gửi khi xem lại | Tính thời gian tới lúc xe ra hoặc thời điểm hủy |
| Trung bình | Dashboard gọi các truy vấn đếm và cộng lặp theo từng ngày, từng tháng | Gộp truy vấn ORM theo kỳ, dùng múi giờ Việt Nam cho cả lọc và nhóm. Dùng kết quả đã tổng hợp cho KPI. [Hướng dẫn hiệu năng Odoo](https://www.odoo.com/documentation/19.0/developer/reference/backend/performance.html) |
| Trung bình | Dashboard chỉ có lịch sử vé, chưa có danh sách khoản thu để đối chiếu nhanh | Thêm danh sách giao dịch đã thu theo ngày thu cho quản trị viên và liên kết sang lịch sử thanh toán |
| Trung bình | Sau khi khởi động lại Docker, Odoo có thể chạy trong khi PostgreSQL vẫn dừng | Cho PostgreSQL tự khởi động lại và bổ sung kiểm tra sẵn sàng của Odoo có kết nối PostgreSQL |
| Thấp | Tên kỹ thuật của bản ghi tạm xuất hiện trên form tác nghiệp | Hiển thị tên tiếng Việt hoặc biển số/mã vé trên form |
| Thấp | Trang in phiếu yêu cầu `/favicon.ico` và nhận HTTP 404 | Dùng favicon hiện có của Odoo qua layout QWeb riêng cho phiếu gửi xe |

Giới hạn theo nhóm được kiểm tra tại ACL, trường dữ liệu và các tác vụ công khai có ghi dữ liệu. [Tài liệu bảo mật Odoo](https://www.odoo.com/documentation/19.0/developer/reference/backend/security.html)

## Kết quả kiểm thử lại

| Hạng mục | Kết quả | Minh chứng |
| --- | --- | --- |
| Bộ kiểm thử Odoo | PASS | 10 bài trên `uth_parking_test`, 0 lỗi và 0 thất bại |
| Đăng nhập, mật khẩu sai, đăng xuất | PASS | Chrome đăng nhập hai vai trò, từ chối mật khẩu sai, đăng xuất và từ chối RPC mới khi phiên đã hết |
| Phân quyền quản trị và bảo vệ | PASS | Thu ngân truy cập được thao tác xe vào/ra. RPC từ vai trò này bị từ chối khi đọc bảng giá, lịch sử thanh toán hoặc tạo yêu cầu hủy |
| Xe vào và mã vé | PASS | Luồng Chrome dùng biển số có dấu phân cách và tạo vé. ORM kiểm tra hai vé có mã khác nhau, biển số trống/sai, xe đã lưu trữ và xe đang gửi |
| Xe ra và thanh toán | PASS | Chrome xác nhận tiền mặt theo biển số và chuyển khoản theo mã vé. Kiểm tra đúng 5.000 VNĐ, giờ ra từ lúc vào trở đi và từ chối tra vé đã đóng. ORM kiểm tra trùng thanh toán và xác nhận thiếu dữ liệu |
| Sức chứa và vé hủy | PASS | ORM kiểm tra khu đầy, khu ngừng hoạt động, giới hạn giảm sức chứa, hủy kèm lý do và thời lượng của vé hủy |
| Tính toàn vẹn PostgreSQL trước và sau cập nhật | PASS | Số lượng và dấu vân tay các trường nghiệp vụ của 501 vé, 489 thanh toán khớp trước và sau. Giữ 12 xe đang gửi, tổng thu 2.445.000 VNĐ. Kiểm tra khóa ngoại, chỉ mục duy nhất và đối chiếu không phát hiện bất nhất |
| Thao tác đồng thời | PASS | Hai phiên tranh chỗ cuối, trả cùng vé hoặc nhận cùng một xe ở hai khu vực. Mỗi cặp chỉ một thao tác thành công |
| Đối chiếu Dashboard và doanh thu | PASS | So sánh KPI với SQL độc lập. Kết quả ngày/tháng/năm gộp theo giờ Việt Nam khớp PostgreSQL. ORM có tình huống vé qua nửa đêm và đổi năm |
| Danh sách, phân trang, Pivot, Graph và in phiếu | PASS | Mở danh sách các model chính, chuyển trang thanh toán, kiểm tra dữ liệu trong XLSX xuất từ Pivot, mở phiếu HTML và hai biểu đồ Odoo của lượt gửi và doanh thu |
| Tìm kiếm và bộ lọc | PASS | Chrome tìm biển có dấu cách/dấu chấm/gạch nối trong ba danh sách xe, vé và thanh toán. Lọc vé đang gửi và đổi phạm vi danh sách trên Dashboard |
| Hóa đơn nháp | PASS | Kiểm tra cả hai quyền bãi xe và kế toán. Hóa đơn nháp bằng VND, thao tác lặp mở lại hóa đơn đã có và tổng doanh thu bãi xe không đổi. Giao dịch thử được hoàn tác trên QA |
| Loading, rỗng, lỗi và phục hồi | PASS | Chrome kiểm tra phản hồi chậm, lỗi RPC mô phỏng và dữ liệu rỗng. ORM kiểm tra KPI và danh sách rỗng trên database thử chưa có vé |
| Responsive và tài nguyên | PASS | Chrome ở 1440, 1280, 768 và 390 px. Kiểm tra Dashboard, form và danh sách, không có lỗi console hoặc 404/500 ngoài dự kiến trong các luồng đã chạy |
| Thiết bị vật lý và tải vận hành | NOT TESTED | Kiểm tra responsive dùng viewport Chrome và kiểm tra đồng thời dùng hai phiên localhost. Chưa đo tải giờ cao điểm hoặc chạy trên tablet/điện thoại vật lý |

Sau lần cập nhật cuối, Odoo và PostgreSQL đều ở trạng thái healthy. Chrome vào được bản cổng 8069 với cả hai vai trò và xác nhận 1.000 chỗ, 12 xe đang gửi, 988 chỗ trống.

## Giao diện trước và sau

- **Dashboard** giữ tên và bố cục hiện tại. Thanh điều hướng của ứng dụng dùng xanh đậm, chú giải dùng ký hiệu màu, số tiền hiển thị rõ đơn vị **VNĐ**. Quản trị viên có thêm danh sách giao dịch theo giờ thu.
- **Xe vào và xe ra** có tiêu đề hướng dẫn, nút tác nghiệp đủ chiều cao để chạm và vùng thông tin tách rõ khỏi phần xác nhận thanh toán. Trên màn hình hẹp, nút chính dùng toàn chiều rộng.
- **Danh sách và phiếu** dùng nhãn trạng thái có màu, cột phụ có thể bật lại, bảng hẹp cuộn trong vùng của bảng. Tab phiếu in dùng tiêu đề tiếng Việt và tải favicon sẵn có.

[Dashboard mobile trước](screenshots/audit/dashboard-mobile-truoc.png) · [Dashboard mobile sau](screenshots/audit/dashboard-mobile-sau.png) · [Form xe vào trên mobile](screenshots/audit/xe-vao-mobile.png). Ảnh chụp từ database QA.

## Hiệu năng

Đo trên cùng database QA bằng Chrome và 9 lần gọi sau lần làm nóng. Dữ liệu đo ở localhost.

| Chỉ số | Trước | Sau |
| --- | ---: | ---: |
| Truy vấn SQL của một lần gọi Dashboard khi bộ nhớ đệm đã dùng | 40 | 8 |
| Trung vị RPC Dashboard | 35,0 ms | 16,2 ms |
| Dung lượng phản hồi Dashboard | 2.823 B | 4.144 B |
| Trung vị RPC đọc 80 dòng thanh toán | 14,7 ms | 12,3 ms |

Phản hồi Dashboard lớn hơn do có thêm tối đa 8 khoản thu. Phần đọc danh sách thanh toán dùng cùng ORM và kích thước trang, thời gian hai lần đo có thể dao động.

## Tệp chỉnh sửa

| Nhóm | Tệp |
| --- | --- |
| Nghiệp vụ và truy vấn | `models/parking.py`, `models/dashboard.py`, `models/demo.py`, `wizard/gate.py` trong addon |
| Quyền và màn hình | `security/ir.model.access.csv`, `views/models.xml`, `views/wizards.xml`, `report/ticket.xml` |
| Dashboard | `static/src/dashboard.js`, `static/src/dashboard.xml`, `static/src/dashboard.scss` |
| Triển khai và kiểm thử | `docker-compose.yml`, `tests/test_parking.py`, `scripts/concurrency_qa.py` |
| Tài liệu và ảnh | `README.md`, `TEST_REPORT.md`, `docs/architecture.md`, `docs/business-process.md`, `docs/database.md`, `docs/user-guide.md`, ba ảnh trong `screenshots/audit/` |

Bản sao database và filestore trước nâng cấp được lưu cục bộ ngoài repository trong `%LOCALAPPDATA%\UTH-SParking-backup-20261213-141856`.

## Chạy lại kiểm thử ORM

```powershell
docker compose run --rm --no-deps odoo odoo -d uth_parking_test '--db-filter=^uth_parking_test$' -u uth_parking --test-enable --test-tags /uth_parking --stop-after-init --no-http
```

Với database kiểm thử mới, dùng `-i uth_parking --without-demo=True` thay cho `-u uth_parking`. Các bước khởi động và tạo bản sao lưu nằm trong [hướng dẫn cài đặt](docs/installation.md).

## Kiểm tra bổ sung form Xe vào

- Chrome 1440 px và 390 px xác nhận form hiển thị hãng đã lưu cho xe cũ, lưu hãng Honda khi tạo xe mới và lưu Benelli khi chọn **Hãng khác** rồi nhập tên.
- Bộ kiểm thử Odoo sau bổ sung có 11 bài đạt. Bài mới xác nhận chọn hãng khi tạo xe, kiểm tra tên hãng tùy chỉnh và bảo toàn hãng trên hồ sơ có sẵn.
