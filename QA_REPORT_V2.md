# QA hồi quy UTH Smart Parking

> Đây là báo cáo hồi quy V2. Các mục SEC mô tả quyền tại thời điểm đợt thử. Trong bản bàn giao, bảo vệ được mở báo cáo và nghiệp vụ bãi xe theo nhóm, còn quản lý tài khoản bị giới hạn. [Báo cáo bàn giao hiện tại](docs/test-report.md)

Ngày 13/12/2026, giờ Việt Nam. Môi trường Windows, Docker Compose, Odoo Community 19.0-20261203, PostgreSQL 16 và Chrome qua Playwright.

Đã đọc `TEST_REPORT.md`, kiểm tra Git diff và tái hiện luồng trên ứng dụng trước khi sửa. Các bài kiểm thử có ghi dữ liệu dùng Compose QA tại cổng 8071, database `uth_parking_test` hoặc database trống `uth_parking_v2_batch`. Bộ dữ liệu số lượng lớn chạy qua wizard và ORM rồi được hoàn tác. Các phép kiểm tra trên cổng 8069 dùng dữ liệu nghiệp vụ chỉ đọc.

## Lỗi tìm thấy

| Mã | Mức | Tái hiện trước khi sửa | Nguyên nhân và cách sửa |
| --- | --- | --- | --- |
| V2-BUG-01 | Cao | Xác nhận Xe vào, trả và thanh toán vé, rồi gửi lại yêu cầu Xe vào từ đúng wizard cũ. PostgreSQL trả về một vé đã đóng và một vé đang gửi mới cho cùng yêu cầu ban đầu | Chống trùng dựa trên trạng thái đang gửi của xe nên mất tác dụng sau khi xe đã ra. Lưu liên kết xác nhận trong wizard cùng giao dịch tạo vé. Yêu cầu cũ nhận mã vé cũ. Ca gửi mới bắt đầu từ một form mới |
| V2-BUG-02 | Trung bình | Gửi lại xác nhận Xe ra sau khi yêu cầu trước đã hoàn tất. Wizard cũ báo không tìm thấy vé dù khoản thu đã được ghi | Wizard tra lại vé đang gửi trước khi biết yêu cầu đó đã thành công. Wizard đã xử lý trả lại cùng xác nhận. Nếu tra cứu lại từ form khác, hệ thống báo rõ mã vé đã hoàn tất thanh toán |

## Kết quả bài thử

| Mã | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
| --- | --- | --- | --- |
| REG-01 | Đăng nhập hai vai trò, từ chối mật khẩu sai và đóng phiên khi đăng xuất | Chrome đăng nhập quản trị và bảo vệ. Đăng nhập sai bị từ chối. RPC sau đăng xuất trả lỗi phiên | PASS |
| REG-02 | Biển trống/sai bị từ chối. Chữ thường, chữ hoa và dấu phân cách tra cùng biển | Các bài ORM kiểm tra đầu vào. Chrome và bài số lượng lớn dùng biển có khoảng trắng/gạch nối, chữ thường và mã vé viết thường | PASS |
| REG-03 | Xe mới lưu hãng. Xe đã có hồ sơ giữ hãng. Chỉ vé đang gửi được trả hoặc hủy theo quyền | Bộ test 12 bài xác nhận hãng cố định và tùy chỉnh, trạng thái xe, vé hủy, khu đầy/ngừng, mã vé duy nhất và quyền ghi | PASS |
| REG-04 | Phiếu tra cứu không tồn tại báo lỗi. Vé đã thu tiền phân biệt được khi tra lại | ORM kiểm tra mã không tồn tại. RPC với vé thật đã đóng trả mã vé và thông báo đã hoàn tất thanh toán | PASS |
| REG-05 | Hóa đơn nháp cần cả hai quyền và không làm tăng doanh thu bãi xe | Hai tài khoản thiếu quyền bị chặn. Tài khoản đủ quyền tạo một hóa đơn nháp 5.000 VND. Mở lại trả cùng hóa đơn và tổng thu giữ nguyên | PASS |
| OPS-01 | Vào và ra cùng phút vẫn tính 5.000 VNĐ, thời gian gửi có thể bằng 0 | Các lượt ra trong bộ dữ liệu lớn dùng cùng mốc giờ vào chuẩn hóa. Mỗi lượt thu đúng 5.000 VNĐ | PASS |
| OPS-02 | Xe nhập trước nửa đêm và trả hôm sau được ghi vào đúng hai ngày | Dùng giờ Việt Nam 23:59 → 00:01. Vé có thời lượng 2 phút. KPI xe vào thuộc hôm trước, lượt ra và khoản thu thuộc hôm sau | PASS |
| OPS-03 | Xe đã ra được gửi lại qua form mới. Gửi lại form cũ không tăng số vé hoặc khoản thu | RPC gửi lặp trước và sau khi trả xe cho cùng mã. Form mới tạo mã khác. Khoản thu cũ vẫn chỉ có một | PASS |
| OPS-04 | Cùng vé được hai người xử lý chỉ ghi một khoản thu | Hai tài khoản khác nhau cùng xác nhận một vé. Một yêu cầu thành công. Yêu cầu còn lại nhận thông báo đã hoàn tất. SQL/ORM cho đúng một khoản thu | PASS |
| OPS-05 | Tranh chỗ cuối và nhận cùng xe ở hai khu vực chỉ một yêu cầu thành công | Chạy lại cả ba kịch bản đồng thời của `scripts/concurrency_qa.py`. Không vượt sức chứa và không có hai vé đang gửi | PASS |
| OPS-06 | Hai bản gửi đồng thời từ cùng form chỉ ghi một lượt nghiệp vụ | Hai phiên gửi cùng wizard Xe vào và Xe ra. Cả hai lần trả về cùng xác nhận. Chỉ có một vé và một khoản thu | PASS |
| NET-01 | Yêu cầu bị chặn trước khi đến server không tạo vé. Thử lại sau reload tạo đúng một vé | Chrome chặn yêu cầu trước server, kiểm tra 0 vé, reload form rồi xác nhận và kiểm tra 1 vé | PASS |
| NET-02 | Mất phản hồi sau khi server tạo vé. Reload rồi xác nhận lại trả mã cũ | Playwright chuyển tiếp yêu cầu, xác nhận server trả thành công, sau đó chặn phản hồi tới trình duyệt. Reload gửi lại cho cùng mã và vẫn chỉ một vé | PASS |
| NET-03 | Mất phản hồi sau khi ghi thu. Reload và xác nhận lại không ghi thêm tiền | Playwright lặp kịch bản ở Xe ra. Trả đúng xác nhận cũ và chỉ có một giao dịch | PASS |
| DATA-01 | 100 xe vào, 70 xe ra, còn 30 và thu 350.000 VNĐ | Dashboard, lịch sử, nhóm doanh thu và PostgreSQL đối chiếu đúng | PASS |
| DATA-02 | 500 xe vào, 350 xe ra, còn 150 và thu 1.750.000 VNĐ | Kết quả trên cùng database tích lũy khớp toàn bộ phép đối chiếu | PASS |
| DATA-03 | 1.000 xe vào, 700 xe ra, còn 300 và thu 3.500.000 VNĐ | Kết quả khớp, không có lệch mã vé, phương thức, người thu hoặc số tiền. Tổng hợp ngày/tháng/năm khớp SQL | PASS |
| SEC-01 | Bảo vệ dùng nghiệp vụ tại cổng và bị chặn dữ liệu quản trị | Thử điều hướng trực tiếp URL lịch sử thanh toán, Pivot doanh thu và cấu hình phí. Odoo chặn cả ba. ACL cũng chặn RPC bảng giá/thanh toán và quyền hủy của bảo vệ | PASS |
| SEC-02 | Nhân viên không thể sửa liên kết xác nhận của wizard | Bài hồi quy ORM dùng tài khoản bảo vệ để sửa trường hệ thống và nhận AccessError | PASS |
| UI-01 | Dashboard hoạt động và không tràn trang tại 1920 × 1080, 1366 × 768, 1024 × 768 và 390 × 844 | Chrome đo chiều rộng tài liệu tại bốn viewport. Kiểm tra loading, dữ liệu rỗng, lỗi RPC mô phỏng và làm mới phục hồi | PASS |
| UI-02 | Danh sách phân trang, lọc và xuất báo cáo vẫn hoạt động | Chrome mở danh sách, chuyển trang, tìm biển có dấu phân cách trên ba danh sách, lọc vé đang gửi, chạy Pivot và tải XLSX, mở phiếu in QWeb | PASS |
| UI-03 | Mười hai màn hình và các nút tác nghiệp chính dùng được tại bốn độ phân giải | 48 lượt mở màn hình. Bấm các nút Xe vào, Xe ra, Lịch sử thanh toán trên Dashboard. Kiểm tra hai biểu đồ Graph và hộp thoại hủy vé, gồm giao diện cập nhật ngay sau hủy. Không phát hiện tràn toàn trang, lỗi JavaScript hoặc 404/500 trong lượt quét giao diện | PASS |
| REC-01 | Odoo QA khởi động lại và giữ nguyên dữ liệu | Healthcheck trả HTTP 200. Số lượng, tổng thu và mã băm bản ghi vé/thanh toán trước và sau restart khớp | PASS |
| REC-02 | Cập nhật module bản chính giữ nguyên dữ liệu đang dùng | Odoo và PostgreSQL healthy. Chrome mở Dashboard với hai vai trò. Mã băm của 501 vé và 489 giao dịch khớp bản trước cập nhật. Có 12 xe đang gửi, 988 chỗ trống và tổng thu lưu trong database là 2.445.000 VNĐ | PASS |
| LIMIT-01 | Đo tải giờ cao điểm nhiều nhân viên và kiểm tra trên thiết bị thật | Phép đo số lượng lớn chạy qua ORM trên localhost. Phép thử tranh chấp dùng hai phiên. Viewport Chrome mô phỏng kích thước thiết bị | NOT TESTED |

Không có record rule riêng trên các model `parking.*` tại môi trường QA. Hai nhóm sử dụng ACL và kiểm tra quyền trong thao tác nghiệp vụ. Phạm vi này là một bãi nhiều khu dùng chung, các vai trò vận hành được tra vé của toàn bãi theo quyền hiện tại.

## Nhật ký và giới hạn còn lại

- PostgreSQL báo xung đột tuần tự hóa khi hai phiên cùng ghi hàng điều phối. Kiểm tra phản hồi và dữ liệu sau retry cho thấy các ràng buộc vé, khoản thu và sức chứa có hiệu lực.
- Khi nhiều phiên Chrome đăng nhập cùng tài khoản QA, nhật ký có hai xung đột ở `mail_presence` của WebSocket Odoo. Các lần thử này không làm mất vé, khoản thu hay quyền truy cập. Chưa sửa đồng bộ trạng thái hiện diện trong Odoo lõi.
- Luồng xử lý khi kết nối trở lại giữ xác nhận trên chính form Odoo đã được lưu. Một form khác hoặc form hết hạn cần tra lại mã vé/biển số trước khi nhận xe hoặc thu tiền.
- Bản sao database và filestore của bản chính trước cập nhật được lưu tại `%LOCALAPPDATA%\UTH-SParking-QA-V2-20261213-143746`.

## Tệp thay đổi

- `addons/uth_parking/wizard/gate.py` giữ liên kết xác nhận trên hai form cổng. Form được sao chép để bắt đầu lượt mới không mang theo liên kết của lượt cũ.
- `addons/uth_parking/models/parking.py` hiển thị tên vé đang gửi hoặc đã thu tiền khi tra lại.
- `addons/uth_parking/tests/test_parking.py` thêm hồi quy gửi lại form và kiểm tra quyền sửa dữ liệu xác nhận.
- `scripts/qa_volume_v2.py` kiểm tra 100/500/1.000 lượt và ngày báo cáo.

## Chạy lại dữ liệu số lượng lớn

Chạy tại thư mục dự án. Database bên dưới dành riêng cho kiểm thử và phải có bảng vé trống. Script kiểm tra tên database trước khi ghi và luôn hoàn tác.

```powershell
docker compose run --rm --no-deps odoo odoo -d uth_parking_v2_batch '--db-filter=^uth_parking_v2_batch$' -i uth_parking --without-demo=True --stop-after-init --no-http
Get-Content -LiteralPath scripts/qa_volume_v2.py | docker compose run --rm --no-deps -T odoo odoo shell -d uth_parking_v2_batch '--db-filter=^uth_parking_v2_batch$' --no-http
```

Bộ thử số lượng lớn chạy qua 1.000 lượt vào, 700 lượt ra và kịch bản qua nửa đêm trong 12,2 giây tại môi trường này. Số đo dùng một phiên ORM và không đại diện cho lưu lượng HTTP thực tế.
