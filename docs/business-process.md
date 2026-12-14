# Nghiệp vụ giữ xe

## Use case

```mermaid
flowchart LR
    Staff["Nhân viên cổng"] --> In(["Nhận xe và tạo vé"])
    Staff --> Out(["Tra vé và trả xe"])
    Staff --> Ops(["Xem tình trạng bãi xe"])
    Manager["Quản trị viên bãi xe"] --> Staff
    Staff --> Master(["Quản lý hồ sơ phương tiện và khu vực"])
    Manager --> Accounts(["Quản lý tài khoản và hồ sơ nhân viên bãi xe"])
    Staff --> Cancel(["Hủy vé đang gửi kèm lý do"])
    Staff --> Rev(["Xem báo cáo và giao dịch"])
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
    F -- Có --> Confirm["Xác nhận thu tiền và trả xe trong hộp thoại"]
    Confirm --> G["Xác minh lại trạng thái vé"]
    G --> H["Ghi thanh toán, đóng vé, trả chỗ trong cùng giao dịch"]
```

| Quy tắc | Cách áp dụng |
| --- | --- |
| Phí lượt | Vé mới áp dụng 5.000 VNĐ/lượt. Vé cũ giữ số tiền đã ghi |
| Xe chưa đăng ký | Cho tạo hồ sơ xe từ biển số và chọn hãng hoặc dòng xe nếu biết |
| Xe đã lưu trữ | Xe vào báo cần khôi phục hồ sơ trong mục Phương tiện trước khi tiếp nhận |
| Biển số xe máy điện | Hai cách nhập `59-MĐ1 123.45` và `59-MD1 123.45` cùng tra về biển số `59MD112345` |
| Tình trạng vé | Đang gửi → Đã trả xe hoặc Đã hủy |
| Hủy vé | Tài khoản có quyền vận hành chỉ được hủy vé đang gửi, cần ghi lý do, vé hủy không phát sinh khoản thu |
| Doanh thu | Chỉ tính giao dịch bãi xe thành công và không cộng lại từ hóa đơn |
| Đối soát | Kiểm tra số tiền thực nhận trước khi chọn đã thu đủ |
