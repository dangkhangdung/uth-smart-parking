# Thiết kế cơ sở dữ liệu

```mermaid
erDiagram
    RES_PARTNER ||--o{ PARKING_STUDENT : "hồ sơ liên hệ"
    PARKING_STUDENT o|--o{ PARKING_VEHICLE : "sở hữu"
    PARKING_STUDENT o|--o{ PARKING_TICKET : "chủ xe lúc nhận"
    PARKING_VEHICLE ||--o{ PARKING_TICKET : "lượt gửi"
    PARKING_ZONE ||--o{ PARKING_TICKET : "khu vực"
    RES_USERS ||--o{ PARKING_TICKET : "nhận xe"
    RES_USERS o|--o{ PARKING_TICKET : "trả hoặc hủy xe"
    PARKING_TICKET ||--o| PARKING_PAYMENT : "xác nhận thu tiền"
    PARKING_TICKET o|--o| ACCOUNT_MOVE : "hóa đơn nháp"
    RES_USERS ||--o{ PARKING_PAYMENT : "thu tiền"
    HR_EMPLOYEE ||--o| PARKING_OPERATOR : "nhân viên"
    RES_USERS o|--o| PARKING_OPERATOR : "tài khoản trực ca"
    PARKING_CONFIG {
        int fee "Phí mặc định VNĐ/lượt"
    }
```

| Model | Dữ liệu và ràng buộc chính |
| --- | --- |
| `parking.student` | Mã chuẩn hóa và duy nhất, liên kết Contacts, lưu trữ hồ sơ nếu ngừng hoạt động |
| `parking.vehicle` | Biển số duy nhất, chuẩn hóa chữ hoa và bỏ khoảng trắng/dấu chấm/gạch nối, có thể gửi vãng lai |
| `parking.zone` | Mã duy nhất, sức chứa dương, sức chứa mới tối thiểu bằng số xe đang gửi |
| `parking.ticket` | Mã tự tăng, tối đa một vé đang gửi cho mỗi xe, chụp phí/biển số tại lúc nhận và lưu người thao tác |
| `parking.payment` | Một giao dịch thành công trên mỗi vé, số tiền và giờ thu cố định theo xác nhận trả xe |
| `parking.config` | Một bản ghi phí mặc định, chỉ quản trị viên sửa |
| `parking.operator` | Hồ sơ nhân sự parking liên kết nhân viên Odoo và tùy chọn tài khoản đăng nhập |

Cột datetime được Odoo lưu theo UTC và hiển thị theo múi giờ tài khoản. Bản ghi giả lập dùng email thuộc miền `example.invalid`. PostgreSQL giữ dữ liệu của các module Odoo, còn filestore giữ nội dung tệp đính kèm.
