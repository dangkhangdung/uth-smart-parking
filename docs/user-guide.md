# Hướng dẫn sử dụng

Mở ứng dụng **UTH Smart Parking** từ menu góc trái của Odoo.

## Nhân viên tại cổng

1. Chọn **Xe vào**, nhập biển số, chọn khu vực và bấm **Xác nhận xe vào**. Bật **Tạo nhanh xe nếu chưa có** cho xe vãng lai. Đọc mã vé trong thông báo thành công.
2. Chọn **Xe ra**. Nhập biển số hoặc mã vé rồi bấm **Tra cứu vé**. Đối chiếu biển số, khu vực, thời gian gửi và phí.
3. Chọn **Tiền mặt** hoặc **Chuyển khoản**, đánh dấu **Đã nhận đủ tiền** rồi bấm **Xác nhận thu tiền và trả xe**. Xác nhận hộp thoại của Odoo để hoàn tất.
4. Mở **Vé gửi xe** để tra lại lượt gửi. Trong chi tiết vé, mở mục **In** để mở phiếu gửi xe HTML và dùng Ctrl+P nếu cần bản giấy hoặc PDF.
5. Theo dõi chỗ trống ở **Tổng quan** hoặc **Khu vực bãi xe**.

## Quản trị viên bãi xe

- **Sinh viên** dùng một liên hệ Odoo và mã sinh viên duy nhất. Hồ sơ có trang phương tiện và lịch sử vé. Dùng bộ lọc **Đã lưu trữ** để tìm hồ sơ ngừng hoạt động.
- **Phương tiện** cho phép gán chủ xe, cập nhật hãng, màu, dòng xe và ghi chú. Cần trả xe trước khi sửa biển số hoặc lưu trữ hồ sơ.
- **Khu vực bãi xe** hiển thị sức chứa và tỷ lệ sử dụng. Cần giải phóng xe trước khi ngừng khu vực. Dùng danh sách khu vực để xem tỷ lệ tại thời điểm hiện tại.
- **Cấu hình → Nhân viên bãi xe** quản lý hồ sơ trực cổng. Tài khoản Odoo được cấp riêng trong **Thiết lập → Người dùng** bởi quản trị hệ thống. Gán đúng nhóm **Nhân viên bãi xe** hoặc **Quản trị bãi xe** và đặt múi giờ `Asia/Ho_Chi_Minh`.
- **Cấu hình → Bảng giá** đặt phí cho các vé mới. Để hủy vé nhập sai, mở vé có trạng thái **Đang gửi**, bấm **Hủy vé** và nhập lý do.
- **Thanh toán** hiển thị các giao dịch đã thu. Trong **Báo cáo → Doanh thu**, dùng lọc theo ngày thu và nhóm theo ngày/tháng/năm, khu vực, người thu hoặc phương thức. Trong **Báo cáo → Lượt gửi xe**, dùng ngày vào/ngày ra và trạng thái. Có thể xuất từ Pivot hoặc menu hành động ở List tùy quyền xuất của tài khoản Odoo.
- Với quyền Invoicing và nhật ký bán hàng có tài khoản doanh thu, mở vé đã thanh toán có liên hệ sinh viên rồi chọn **Hóa đơn nháp**. Bút toán và đối soát trên Odoo do bộ phận kế toán xử lý.

## Phân quyền

| Chức năng | Bảo vệ | Quản trị bãi xe |
| --- | --- | --- |
| Nhận, trả xe và xác nhận thu tiền | Có | Có |
| Xem vé, biển số và tình trạng bãi | Có | Có |
| Xem hồ sơ và thông tin liên hệ sinh viên | — | Có |
| Quản lý giá, khu vực, nhân viên và hủy vé đang gửi | — | Có |
| Xem giao dịch, doanh thu tổng hợp và báo cáo tài chính | — | Có |
| Xóa vé hoặc thanh toán | — | — |

Quản trị hệ thống chịu trách nhiệm cấp tài khoản, phân nhóm và lưu bản sao. Thông tin liên hệ trong ứng dụng Contacts dùng quyền của chính Contacts.
