# UTH Smart Parking

Đề tài nghiên cứu và triển khai hệ thống quản lý bãi giữ xe máy UTH trên Odoo ERP. Ứng dụng `uth_parking` chạy trên Odoo Community 19 với PostgreSQL 16, phục vụ nhân viên tại cổng và quản trị viên bãi xe.

## Chạy trên máy khác

Cài [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/), khởi động Docker, rồi mở PowerShell tại thư mục này.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
docker compose up -d
docker compose ps -a
```

Mở [trang đăng nhập UTH Smart Parking](http://localhost:8069/web/login). Database `uth_parking` và module được khởi tạo tự động. Sau khi đăng nhập bằng tài khoản vận hành, Odoo mở trang **Tổng quan**.

| Tài khoản vận hành | Vai trò | Mật khẩu |
| --- | --- | --- |
| `admin` | Quản trị viên | Mật khẩu hiện tại. Khi khởi tạo database mới, mật khẩu ban đầu lấy từ `PARKING_ADMIN_PASSWORD` trong `.env`. |
| `baove01` đến `baove05` | Nhân viên bảo vệ | Mật khẩu riêng do quản trị viên cấp. Các tài khoản bảo vệ cần được tạo hoặc cấp trên mỗi database mới. |

`parking.manager` và `parking.staff` là tài khoản mẫu, hiện đã được lưu trữ trên database vận hành. Trên database mới, chỉ có các tài khoản mẫu này khi chọn nạp dữ liệu demo. Quản trị viên có thể đặt lại mật khẩu bảo vệ từ mục **Quản lý tài khoản**.

## Chức năng

- Nhận xe theo biển số, phát mã vé bằng Odoo Sequence và ghi phí cố định 5.000 VNĐ/lượt vào vé mới.
- Tra vé theo biển số hoặc mã vé, xác nhận đã thu tiền mặt hay chuyển khoản, hoàn tất vé và trả lại chỗ trong cùng giao dịch.
- Quản lý xe máy theo biển số, hãng, dòng xe và màu. Quản lý khu vực và nhân viên liên kết Employees. Quản trị viên có thể xem mức phí và hủy vé đang gửi kèm lý do.
- Dashboard OWL, báo cáo doanh thu và lượt gửi bằng Pivot/Graph/List, phiếu gửi xe QWeb in từ trình duyệt.
- Dữ liệu trình diễn gồm 120 xe, 3 khu vực, 5 nhân viên, 500 lượt gửi và 2 vai trò đăng nhập.

## Tài liệu và cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `addons/uth_parking/` | Models, wizards, giao diện Odoo, ACL, dữ liệu, OWL/SCSS, báo cáo và bộ test |
| `config/` | Cấu hình Odoo |
| `scripts/` | Tạo cấu hình cục bộ, khởi tạo/seed và kiểm thử đồng thời |
| `screenshots/` | Ảnh chụp trình duyệt từ ứng dụng |
| `docs/` | [Cài đặt và sao lưu](docs/installation.md), [kiến trúc](docs/architecture.md), [dữ liệu](docs/database.md), [nghiệp vụ](docs/business-process.md), [sử dụng](docs/user-guide.md) |

Xem kết quả mới nhất trong [TEST_REPORT.md](TEST_REPORT.md).

Phạm vi hiện tại là một bãi xe máy dùng chung với các khu A/B/C. Các giao dịch chuyển khoản được nhân viên xác nhận thủ công. Trước khi đưa vào vận hành thực tế, cần thiết lập tài khoản riêng, phân quyền và quy trình đối soát, sao lưu định kỳ.
