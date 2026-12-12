# Kiến trúc

```mermaid
flowchart LR
    A["Trình duyệt localhost"] --> B["Odoo Community 19"]
    subgraph B["Odoo Community 19"]
        UI["OWL Dashboard và Odoo Views"] --> M["ORM uth_parking và wizard cổng"]
        M --> ERP["Contacts, Employees, Invoicing"]
        M --> P["QWeb, Pivot, Graph"]
    end
    M --> DB[("PostgreSQL 16")]
    ERP --> DB
    B --> FS[("Volume Odoo filestore")]
    DB --> V[("Volume PostgreSQL")]
    I["Compose init"] --> DB
```

Màn hình OWL gọi `parking.ticket.dashboard_data` qua service ORM. Các thẻ vận hành đọc vé và khu vực. Doanh thu tổng hợp từ thanh toán thành công. Mốc ngày và tháng tính theo `Asia/Ho_Chi_Minh`. Các cửa sổ 7, 30 và 90 ngày áp dụng cho danh sách gần đây, còn biểu đồ có phạm vi ghi ngay trên tiêu đề.

Odoo áp dụng ACL theo hai nhóm. Các thao tác cổng xác minh quyền và dùng quyền nâng cao chỉ cho ghi dữ liệu nghiệp vụ cố định. Lịch sử vé, thanh toán và thông tin sinh viên có các giới hạn ghi hoặc đọc ngay ở backend. Người dùng kỹ thuật sở hữu database có quyền quản trị cao hơn.

Các thao tác thay đổi chỗ trống cập nhật một cột phiên bản trên khu vực trong cùng transaction. Xe vào cũng khóa xe, còn thao tác trả/hủy khóa vé. Khi hai giao dịch dùng cùng ảnh chụp dữ liệu, PostgreSQL phát hiện xung đột và cơ chế retry Odoo kiểm tra lại trên dữ liệu mới. Chỉ mục duy nhất có điều kiện bảo vệ vé đang gửi. Ràng buộc duy nhất theo vé bảo vệ thanh toán.

Module dùng các điểm mở rộng tiêu chuẩn của [Odoo ORM](https://www.odoo.com/documentation/19.0/developer/reference/backend/orm.html). Seed nằm trong `models/demo.py` và được gọi từ `scripts/initialize.py` để nhận mật khẩu qua môi trường và tạo ngày tương đối theo thời điểm cài đặt.

## Hướng phát triển

Nếu đưa vào sử dụng thật, ưu tiên tập huấn nhân viên, cấp riêng tài khoản từng ca, lưu trữ dữ liệu theo chính sách trường và theo dõi sức chứa theo khung giờ trong lịch sử. Trước khi mở mạng nội bộ, cần cấu hình HTTPS, sao lưu định kỳ và kiểm thử tải theo lượng xe thực tế.
