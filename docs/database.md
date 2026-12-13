# Thiết kế cơ sở dữ liệu

```mermaid
erDiagram
    PARKING_VEHICLE ||--o{ PARKING_TICKET : "lượt gửi"
    PARKING_ZONE ||--o{ PARKING_TICKET : "khu vực"
    RES_USERS ||--o{ PARKING_TICKET : "nhận xe"
    RES_USERS o|--o{ PARKING_TICKET : "trả hoặc hủy xe"
    PARKING_TICKET ||--o| PARKING_PAYMENT : "xác nhận thu tiền"
    RES_USERS ||--o{ PARKING_PAYMENT : "thu tiền"
    HR_EMPLOYEE ||--o| PARKING_OPERATOR : "nhân viên"
    RES_USERS o|--o| PARKING_OPERATOR : "tài khoản trực ca"
    PARKING_CONFIG {
        int fee "Phí cố định VNĐ/lượt"
    }
```

| Model | Dữ liệu và ràng buộc chính |
| --- | --- |
| `parking.vehicle` | Biển số duy nhất, chuẩn hóa chữ hoa và bỏ khoảng trắng/dấu chấm/gạch nối, có thể gửi vãng lai |
| `parking.zone` | Mã duy nhất, sức chứa dương, sức chứa mới tối thiểu bằng số xe đang gửi |
| `parking.ticket` | Mã tự tăng, tối đa một vé đang gửi cho mỗi xe, chụp phí/biển số tại lúc nhận và lưu người thao tác |
| `parking.payment` | Một giao dịch thành công trên mỗi vé, số tiền và giờ thu cố định theo xác nhận trả xe |
| `parking.config` | Một bản ghi tham chiếu mức phí cố định 5.000 VNĐ/lượt, chỉ đọc với tài khoản vận hành |
| `parking.operator` | Hồ sơ nhân sự parking liên kết nhân viên Odoo và tùy chọn tài khoản đăng nhập |
| `parking.account.event` | Nhật ký quản trị tài khoản theo công ty, người thực hiện, tài khoản chịu tác động và thời điểm tạo |

Cột datetime được Odoo lưu theo UTC và hiển thị theo múi giờ tài khoản. PostgreSQL giữ dữ liệu của các module Odoo, còn filestore giữ nội dung tệp đính kèm.

Bảng `parking.student` và các liên kết chủ xe, hóa đơn cũ được giữ để bảo toàn database sau cập nhật. Màn hình và phân quyền nghiệp vụ của bảng này đã được gỡ. Lượt gửi mới dùng thông tin xe và vé.
