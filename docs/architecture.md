# Kiến trúc

```mermaid
flowchart LR
    A["Trình duyệt localhost"] --> B["Odoo Community 19"]
    subgraph B["Odoo Community 19"]
        UI["OWL Dashboard và Odoo Views"] --> M["ORM uth_parking và wizard cổng"]
        M --> ERP["Nhân sự Odoo"]
        M --> P["QWeb, Pivot, Graph"]
    end
    M --> DB[("PostgreSQL 16")]
    ERP --> DB
    B --> FS[("Volume Odoo filestore")]
    DB --> V[("Volume PostgreSQL")]
    I["Compose init"] --> DB
```

Màn hình OWL gọi `parking.ticket.dashboard_data` qua service ORM. Các thẻ vận hành đọc vé và khu vực. Doanh thu tổng hợp từ thanh toán thành công. Báo cáo gộp lượt vào, lượt ra và khoản thu theo ngày hoặc tháng với múi giờ `Asia/Ho_Chi_Minh`. Các cửa sổ 7, 30 và 90 ngày áp dụng cho hai danh sách gần đây. Biểu đồ có phạm vi ghi ngay trên tiêu đề.

Odoo áp dụng ACL theo hai nhóm. Các thao tác cổng xác minh quyền và dùng quyền nâng cao chỉ cho ghi dữ liệu nghiệp vụ cố định. Lịch sử vé và thanh toán có các giới hạn ghi hoặc đọc tại backend. Người dùng kỹ thuật sở hữu database có quyền quản trị cao hơn.

Hai nhóm được cấp quyền vận hành bãi xe như nhau. RPC quản lý tài khoản chỉ mở cho quản trị bãi xe và chỉ thay đổi tài khoản bảo vệ trong cùng công ty với bộ quyền vận hành. Màn hình quản trị dùng `res.users` và lưu nhật ký theo công ty. Mật khẩu được truyền vào cơ chế băm của Odoo, còn khóa tài khoản thu hồi phiên đăng nhập cũ. Bảo vệ đổi mật khẩu của chính mình bằng xác thực mật khẩu hiện tại.

Custom addon cung cấp thanh điều hướng riêng, chọn Dashboard khi đăng nhập và giới hạn các ứng dụng được trả về từ menu Odoo. Các tài khoản vận hành chỉ tải được tác vụ bãi xe. Record Rules giới hạn dữ liệu của các ứng dụng ngoài phạm vi, đồng thời để lại quyền đọc liên hệ của chính tài khoản và công ty phục vụ phiên làm việc. Nhóm quản trị hệ thống có lối vào Thiết lập Odoo riêng. Màn hình chào mừng OdooBot được bỏ qua cho tài khoản vận hành bị giới hạn Thảo luận để tránh lỗi sau khi đăng nhập.

Các thao tác thay đổi chỗ trống cập nhật một cột phiên bản trên khu vực trong cùng transaction. Xe vào cũng khóa xe, còn thao tác trả/hủy khóa vé. Khi hai giao dịch dùng cùng ảnh chụp dữ liệu, PostgreSQL phát hiện xung đột và cơ chế retry Odoo kiểm tra lại trên dữ liệu mới. Chỉ mục duy nhất có điều kiện bảo vệ vé đang gửi. Ràng buộc duy nhất theo vé bảo vệ thanh toán.

Module dùng các điểm mở rộng tiêu chuẩn của [Odoo ORM](https://www.odoo.com/documentation/19.0/developer/reference/backend/orm.html). Seed nằm trong `models/demo.py` và được gọi từ `scripts/initialize.py` để nhận mật khẩu qua môi trường và tạo ngày tương đối theo thời điểm cài đặt.

## Hướng phát triển

Nếu đưa vào sử dụng thật, ưu tiên tập huấn nhân viên, cấp riêng tài khoản từng ca, lưu trữ dữ liệu theo chính sách trường và theo dõi sức chứa theo khung giờ trong lịch sử. Trước khi mở mạng nội bộ, cần cấu hình HTTPS, sao lưu định kỳ và kiểm thử tải theo lượng xe thực tế.
