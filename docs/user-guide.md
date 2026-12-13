# Hướng dẫn sử dụng

Đăng nhập để mở **Tổng quan bãi xe**. Thanh bên có các mục vận hành, báo cáo và cấu hình theo quyền. Trên điện thoại, bấm biểu tượng menu ở góc trái để mở thanh bên. Quản trị viên hệ thống có thể vào **Thiết lập Odoo** từ cuối thanh bên.

## Nhân viên tại cổng

1. Chọn **Xe vào**, nhập biển số và chọn khu vực. Với xe chưa có hồ sơ, giữ tùy chọn **Tạo hồ sơ xe mới**, rồi chọn hãng nếu biết. Chọn **Hãng khác** để nhập tên hãng. Với xe đã có hồ sơ, form hiển thị hãng đã lưu. Bấm **Xác nhận xe vào** và đọc mã vé trong thông báo thành công.
2. Chọn **Xe ra**. Nhập biển số hoặc mã vé rồi bấm **Tra cứu vé**. Đối chiếu biển số, khu vực, thời gian gửi và phí.
3. Chọn **Tiền mặt** hoặc **Chuyển khoản**, đánh dấu **Đã nhận đủ tiền** rồi bấm **Xác nhận thu tiền và trả xe**. Xác nhận hộp thoại của Odoo để hoàn tất.
4. Mở **Vé gửi xe** để tra lại lượt gửi. Trong chi tiết vé, mở mục **In** để mở phiếu gửi xe HTML và dùng Ctrl+P nếu cần bản giấy hoặc PDF.
5. Theo dõi xe đang gửi, lượt vào và lượt ra hôm nay ở **Tổng quan**. Số chỗ trống nằm ngay dưới cụm chỉ số hoặc trong **Khu vực bãi xe**.

## Quản trị viên bãi xe

- Trên **Tổng quan**, biểu đồ doanh thu có hai kỳ xem **7 ngày** và **12 tháng**. Đổi kỳ bằng ô chọn ngay trên biểu đồ.
- **Phương tiện** lưu biển số, hãng, dòng xe, màu và ghi chú, kèm lịch sử gửi của xe. Cần trả xe trước khi sửa biển số hoặc lưu trữ hồ sơ.
- **Khu vực bãi xe** hiển thị chỗ trống, số xe đang gửi và sức chứa theo từng thẻ. Bấm vào một thẻ để mở chi tiết hoặc chuyển sang chế độ danh sách ở góc trên. Cần giải phóng xe trước khi ngừng khu vực.
- **Cấu hình → Nhân viên bãi xe** hiển thị họ tên, tên đăng nhập và trạng thái tài khoản. Hồ sơ đã lưu trữ xem được qua bộ lọc cùng tên. Tạo tài khoản ở **Cấu hình → Quản lý tài khoản** sẽ tạo luôn hồ sơ nhân viên bảo vệ. Mật khẩu tạm thời hiện một lần khi tạo hoặc đặt lại.
- Trong **Quản lý tài khoản**, dùng bộ lọc theo tên, vai trò hoặc trạng thái. Bấm **Khóa** để ngừng đăng nhập và kết thúc phiên cũ. **Nhật ký tài khoản** ghi người thao tác, tài khoản và thời điểm.
- Người dùng đổi mật khẩu của mình qua **Cấu hình → Đổi mật khẩu**, nhập mật khẩu hiện tại rồi đăng nhập lại sau khi đổi.
- **Cấu hình → Bảng giá** hiển thị phí cố định 5.000 VNĐ/lượt. Để hủy vé nhập sai, mở vé có trạng thái **Đang gửi**, bấm **Hủy vé** và nhập lý do.
- **Thanh toán** hiển thị các giao dịch đã thu. Trong **Báo cáo → Doanh thu**, chọn khoảng thời gian để xem tổng tiền, tiền mặt và chuyển khoản. Bấm **Xem từng giao dịch** để đối chiếu khoản thu, hoặc **Bảng nâng cao và Excel** để nhóm số liệu và xuất bảng.
- Trong **Báo cáo → Lượt gửi xe**, chọn khoảng thời gian để xem tổng lượt vào, số vé đang gửi, đã trả xe và đã hủy. Báo cáo tính theo ngày xe vào. Chọn **Xem từng vé** để tra cứu các vé trong kỳ, hoặc **Bảng nâng cao và Excel** để xuất bảng.

## Phân quyền

| Chức năng | Bảo vệ | Quản trị bãi xe |
| --- | --- | --- |
| Nhận, trả xe và xác nhận thu tiền | Có | Có |
| Xem vé, biển số và tình trạng bãi | Có | Có |
| Xem bảng giá, quản lý khu vực và hủy vé đang gửi | Có | Có |
| Xem giao dịch, doanh thu tổng hợp và xuất báo cáo | Có | Có |
| Đổi mật khẩu cá nhân | Có | Có |
| Quản lý hồ sơ nhân viên, tài khoản bảo vệ và nhật ký quản trị | — | Có |
| Xóa vé hoặc thanh toán | — | — |

Quản trị hệ thống chịu trách nhiệm cấp tài khoản, phân nhóm và lưu bản sao. Thông tin liên hệ trong ứng dụng Contacts dùng quyền của chính Contacts.
