# Nghiệp vụ giữ xe

## Use case

```mermaid
flowchart LR
    Staff["Nhân viên cổng"] --> In(["Nhận xe và tạo vé"])
    Staff --> Out(["Tra vé và trả xe"])
    Staff --> Ops(["Xem tình trạng bãi xe"])
    Manager["Quản trị viên bãi xe"] --> Staff
    Manager --> Master(["Quản lý hồ sơ, nhân viên, khu vực và mức phí"])
    Manager --> Cancel(["Hủy vé đang gửi kèm lý do"])
    Manager --> Rev(["Xem báo cáo và giao dịch"])
```

## Xe vào

```mermaid
flowchart TD
    A["Nhập biển số và chọn khu vực"] --> B{"Xe hợp lệ, khu vực còn chỗ?"}
    B -- Không --> G["Báo nguyên nhân và cho phép chỉnh lại"]
    B -- Có --> C{"Xe đã có hồ sơ?"}
    C -- "Chưa, cho phép tạo nhanh" --> D["Tạo xe vãng lai"]
    C -- Có --> E{"Xe đang gửi?"}
    C -- "Chưa, chưa chọn tạo nhanh" --> G
    D --> E
    E -- Có --> G
    E -- Không --> F["Tạo mã vé, chụp phí và ghi giờ vào"]
```

## Xe ra

```mermaid
flowchart TD
    A["Nhập biển số hoặc mã vé"] --> B{"Tìm thấy vé đang gửi?"}
    B -- Không --> C["Báo lỗi và cho phép tra lại"]
    B -- Có --> D["Đối chiếu xe, khu vực, thời gian và phí"]
    D --> E["Chọn tiền mặt hoặc chuyển khoản"]
    E --> F{"Xác nhận đã nhận đủ tiền?"}
    F -- Không --> D
    F -- Có --> G["Xác minh lại trạng thái vé"]
    G --> H["Ghi thanh toán, đóng vé, trả chỗ trong cùng giao dịch"]
```

| Quy tắc | Cách áp dụng |
| --- | --- |
| Phí lượt | Mức khởi tạo 5.000 VNĐ. Thay đổi phí chỉ áp dụng vé mới |
| Xe chưa đăng ký | Cho tạo nhanh xe từ biển số, chủ xe có thể để trống |
| Tình trạng vé | Đang gửi → Đã hoàn tất hoặc Đã hủy |
| Hủy vé | Chỉ quản trị, chỉ khi đang gửi, cần ghi lý do và không phát sinh khoản thu |
| Doanh thu | Chỉ tính giao dịch bãi xe thành công và không cộng lại từ hóa đơn |
| Đối soát | Kiểm tra số tiền thực nhận trước khi chọn đã thu đủ. Hóa đơn nháp là tùy chọn kế toán |
