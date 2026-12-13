# Kiểm thử giao diện và hồi quy UTH Smart Parking

> Đây là báo cáo UI/UX trước khi hoàn tất sidebar. Mục Sinh viên và một số giới hạn báo cáo trong bảng là kết quả của giao diện tại thời điểm đó. Bản bàn giao đã gỡ màn hình Sinh viên và kiểm thử lại điều hướng. [Báo cáo bàn giao hiện tại](docs/test-report.md)

Ngày 13/12/2026, giờ Việt Nam. Môi trường Windows, Docker Compose, Odoo Community 19, PostgreSQL 16 và Chrome qua Playwright. Các ca nhận xe, thanh toán, hủy vé và tranh chấp chạy trên cổng QA 8071 hoặc database kiểm thử. Cổng 8069 được kiểm tra sau khi cập nhật module, dùng dữ liệu nghiệp vụ chỉ đọc.

Đã đối chiếu mã nguồn và báo cáo `TEST_REPORT.md`, `QA_REPORT_V2.md`. Đợt này mở 21 màn hình trước và sau chỉnh sửa ở mỗi kích thước 1920 × 1080, 1366 × 768, 1024 × 768 và 390 × 844. Bản tại cổng 8069 được mở lại đủ 21 màn hình ở 1366 × 768 và 390 × 844.

## Kết quả trước và sau

Ảnh lấy từ Chrome trên cổng QA. Các phép thử tạo thêm vé và thanh toán trong database này, vì vậy số liệu ở một số cặp ảnh có thể khác nhau. Bản chính được đối chiếu riêng bằng PostgreSQL.

| Màn hình | Trước | Sau |
| --- | --- | --- |
| Đăng nhập | Ô nhập có placeholder tiếng Anh, màn hình chưa ghi tên ứng dụng. [Ảnh trước](screenshots/final-uiux/dang-nhap-1366-truoc.png) | Hiển thị tên UTH Smart Parking, nhãn tiếng Việt và điều khiển chính cao ít nhất 44 px. Logo doanh nghiệp vẫn dùng nguồn của Odoo. [Ảnh sau](screenshots/final-uiux/dang-nhap-1366-sau.png) |
| Tổng quan | 9 thẻ số liệu và 3 biểu đồ cạnh tranh sự chú ý. [Ảnh trước](screenshots/final-uiux/dashboard-1366-truoc.png) | Ưu tiên xe đang gửi, xe vào, xe ra và doanh thu hôm nay theo quyền. Chỉ số bổ sung nằm cùng một cụm. Biểu đồ doanh thu đổi kỳ 7 ngày hoặc 12 tháng tại chỗ. [Ảnh sau](screenshots/final-uiux/dashboard-1366-sau.png) |
| Xe ra, mobile | Nhãn và giá trị xếp thành nhiều dòng riêng. Phần thanh toán ở sát mép dưới, nút xác nhận nằm ngoài màn hình sau tra vé. [Ảnh trước](screenshots/final-uiux/xe-ra-390-truoc.png) | Vé và tiền cần thu chia thành hai khối gọn. Có thể chạm cả lựa chọn tiền mặt, chuyển khoản hoặc dòng đã nhận đủ tiền. Nút xác nhận nằm trọn trong viewport 390 × 844 của ca thử. [Ảnh sau](screenshots/final-uiux/xe-ra-390-sau.png) |
| Vé gửi xe, mobile | Trạng thái nằm sau khu vực và giờ vào, cần cuộn bảng mới thấy. [Ảnh trước](screenshots/final-uiux/ve-390-truoc.png) | Trạng thái nằm ngay sau biển số. Nhãn **Đã trả xe** hiển thị đầy đủ ở các dòng kiểm tra. [Ảnh sau](screenshots/final-uiux/ve-390-sau.png) |
| Báo cáo nâng cao | Navbar chuyển sang màu mặc định khi mở Pivot. [Ảnh trước](screenshots/final-uiux/pivot-thu-1366-truoc.png) | Navbar giữ màu xanh UTH khi mở Pivot và Graph. Công cụ phân tích, tìm kiếm và xuất Excel tiếp tục dùng điều khiển gốc của Odoo. [Ảnh sau](screenshots/final-uiux/pivot-thu-1366-sau.png) |

Các cải tiến khác gồm giữ biểu mẫu hồ sơ ở chiều rộng dễ đọc, đánh dấu menu đang dùng ở các luồng chính, chuẩn hóa nền đầu bảng và đưa số tiền về trước trong danh sách thanh toán. Số tiền, mã vé và biển số vẫn có thể dùng để đối chiếu. Cột ít dùng có thể bật lại qua bộ chọn cột của Odoo. Form Xe vào giữ ô biển số, chọn khu vực, tra hãng/dòng xe và nút nhận xe.

## Ma trận kiểm thử

| Mã | Hạng mục | Kết quả thực tế | Trạng thái |
| --- | --- | --- | --- |
| UI-01 | Đăng nhập, trạng thái sai mật khẩu, đăng xuất | Chrome đăng nhập hai vai trò, từ chối mật khẩu sai và chặn gọi dữ liệu nghiệp vụ sau đăng xuất | PASS |
| UI-02 | Tổng quan và điều hướng | 4 chỉ số chính cho quản trị, 3 cho bảo vệ. Chuyển kỳ biểu đồ cho đúng 7 ngày hoặc 12 tháng mà không thêm RPC. Menu mobile và nút đi thẳng tới Xe vào, Xe ra, lịch sử thanh toán hoạt động | PASS |
| UI-03 | Xe vào và Xe ra trên bốn kích thước | Mở form, tra vé có thật trên QA, đo chống tràn toàn trang. Trên mobile, chạm lựa chọn thanh toán, tích đã nhận tiền, mở và đóng hộp thoại xác nhận, vé vẫn đang gửi sau khi bấm hủy | PASS |
| UI-04 | Vé, Sinh viên, Phương tiện, Khu vực bãi xe, Thanh toán, Nhân viên bãi xe | Mở danh sách và chi tiết từng mục tại bốn kích thước. Tìm biển có dấu phân cách ở Vé, Phương tiện và Thanh toán. Lọc vé đã trả và chuyển trang danh sách thanh toán | PASS |
| UI-05 | Doanh thu, Lượt gửi xe và báo cáo nâng cao | Đổi kỳ, mở danh sách đúng kỳ, chọn Graph và tải XLSX của cả hai báo cáo. Số tiền và số lượt gửi trên bản chính khớp PostgreSQL. Kiểm tra quyền truy cập trực tiếp của bảo vệ với cả hai báo cáo | PASS |
| UI-06 | Cấu hình phí, cài đặt Odoo, người dùng, nhóm | Bảng giá mở đúng 5.000 VNĐ. Quản trị hệ thống mở được cài đặt, danh sách và biểu mẫu người dùng, danh sách nhóm. Bảo vệ bị từ chối tại các màn hình tài chính và cấu hình đã kiểm tra | PASS |
| UI-07 | Màn hình phụ và trạng thái | Mở phiếu gửi xe HTML, mở hộp thoại hủy vé, nhập lý do và xác minh vé đã hủy. Mô phỏng Dashboard tải chậm, rỗng và lỗi RPC, sau đó dùng Làm mới để phục hồi | PASS |
| UI-08 | Tài nguyên và responsive | 84 lượt mở trên QA mỗi vòng và 42 lượt mở trên bản chính. Không phát hiện lỗi JavaScript hoặc HTTP 404/500 trong các lượt quét. Bảng rộng cuộn trong vùng bảng | PASS |
| UI-09 | Thao tác thanh toán nằm ngoài màn hình trước khi chỉnh | Ảnh Chrome 390 × 844 cho thấy phải cuộn qua khối thông tin vé để tới vùng thanh toán | FAIL, bản trước |
| UI-10 | Trạng thái vé bị khuất trước khi chỉnh | Ảnh Chrome 390 × 844 cho thấy trạng thái nằm ngoài phần bảng đang hiển thị | FAIL, bản trước |
| OPS-01 | Xe vào, xe ra, cả hai phương thức thu | Chrome tạo và trả vé bằng tiền mặt theo biển số và chuyển khoản theo mã vé. PostgreSQL ghi 5.000 VNĐ mỗi lượt. Tra lại vé đã hoàn tất nhận thông báo phù hợp | PASS |
| OPS-02 | Dữ liệu thiếu, biển số sai, trùng biển và mã vé | 15 bài ORM chạy thành công, gồm đầu vào không hợp lệ, sức chứa, chuỗi mã vé, vé đã hủy, quyền và chống ghi trùng | PASS |
| OPS-03 | Hai phiên, bấm lặp và xe quay lại | Thử tranh chỗ cuối, nhận cùng xe ở hai khu vực, trả cùng vé từ hai tài khoản, lặp trên cùng form và tạo lượt mới sau khi xe đã ra. Không phát sinh vé hoặc khoản thu trùng | PASS |
| OPS-04 | Mất kết nối và tải lại | Chrome mô phỏng chặn trước khi server nhận và mất phản hồi sau khi commit. Tải lại và thao tác lại trả đúng kết quả. Mỗi lượt chỉ có một vé và một khoản thu | PASS |
| DATA-01 | 100/500/1.000 lượt, cùng phút và qua nửa đêm | Kết quả lần lượt còn 30/150/300 xe sau 70/350/700 lượt trả. Doanh thu 350.000/1.750.000/3.500.000 VNĐ. Ca vào hôm trước, ra hôm sau ghi vào đúng ngày và tính một lượt. Database thử hoàn tác sau khi chạy | PASS |
| DATA-02 | Đối chiếu số liệu, khởi động lại bản chính | KPI và gộp doanh thu ngày, tháng, năm khớp SQL. Odoo healthy sau cập nhật. Số lượng, tổng thu và mã băm của 502 vé, 489 thanh toán khớp trước và sau. Kiểm tra khóa và dữ liệu nghiệp vụ không phát hiện bất nhất | PASS |
| SEC-01 | Quyền của bảo vệ và quản trị | Kiểm tra ACL, nhóm và truy cập URL trực tiếp trên môi trường QA. Bảo vệ hoạt động ở cổng. Dữ liệu tài chính, phí, nhân viên và cấu hình được giới hạn theo các lần thử | PASS |
| LIMIT-01 | Thiết bị thật, tải đồng thời giờ cao điểm và hạ tầng email/passkey | Kiểm thử responsive dùng viewport Chrome. Đã chạy hai phiên đồng thời và dữ liệu lớn qua ORM. Chưa thử trên thiết bị vật lý, chưa đo tải HTTP giờ cao điểm, chưa thực hiện gửi email đặt lại mật khẩu hoặc xác thực passkey thực tế | NOT TESTED |
| LIMIT-02 | In vật lý và hóa đơn kế toán đầy đủ | Đã mở phiếu HTML và xuất báo cáo XLSX. Chưa thử máy in vật lý, chưa chạy quy trình hạch toán và đối soát hóa đơn trong đợt giao diện này | NOT TESTED |

## Nghiệp vụ và hiệu năng

- Đợt này không phát hiện lỗi nghiệp vụ mới trong các ca đã chạy. Thay đổi tại model chỉ cập nhật nhãn hiển thị của trạng thái `done` thành **Đã trả xe**. Phí 5.000 VNĐ, các mã trạng thái, ràng buộc và số phiên bản Odoo giữ nguyên.
- Một lần tải Dashboard đã làm nóng dùng 8 truy vấn SQL. Trung vị 9 lần RPC Dashboard đo trên cổng QA là khoảng 16,4 ms. Đây là phép đo localhost.
- PostgreSQL vẫn có thể ghi nhận xung đột tuần tự hóa khi hai phiên cạnh tranh cùng vé hoặc cùng khu vực. Kiểm tra phản hồi và dữ liệu sau khi retry cho thấy chỉ một thao tác nghiệp vụ thành công trong các ca tranh chấp.
- Bảng có nhiều cột vẫn cuộn ngang bên trong bảng trên màn hình nhỏ. Tên khu vực dài có thể rút gọn trong danh sách và đọc đầy đủ khi mở chi tiết.

## Tệp thay đổi trong đợt này

- `addons/uth_parking/__manifest__.py`, `views/login.xml` và `static/src/login.scss` cấu hình màn hình đăng nhập của module.
- `addons/uth_parking/views/models.xml` và `views/wizards.xml` sắp xếp form, bảng và các nút thao tác.
- `addons/uth_parking/static/src/dashboard.js`, `dashboard.xml` và `dashboard.scss` điều chỉnh Dashboard, biểu đồ, phân cấp hiển thị và kiểu dùng chung cho các màn hình của module.
- `addons/uth_parking/models/parking.py` thống nhất tên hiển thị của trạng thái đã trả xe.
- `docs/user-guide.md`, báo cáo này và ảnh chụp trong `screenshots/final-uiux/`.
