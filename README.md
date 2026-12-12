# UTH Smart Parking

Đề tài nghiên cứu và triển khai hệ thống quản lý bãi giữ xe máy UTH trên Odoo ERP. Ứng dụng `uth_parking` chạy trên Odoo Community 19 với PostgreSQL 16, phục vụ nhân viên tại cổng và quản trị viên bãi xe.

## Chạy trên máy khác

Cài [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/), khởi động Docker, rồi mở PowerShell tại thư mục này.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
docker compose up -d
docker compose ps -a
```

Mở [UTH Smart Parking](http://localhost:8069). Database `uth_parking` và module được khởi tạo tự động. Mở menu ứng dụng ở góc trên trái và chọn **UTH Smart Parking**.

| Tài khoản | Vai trò | Tên biến mật khẩu trong `.env` |
| --- | --- | --- |
| `parking.manager` | Quản trị nghiệp vụ demo | `PARKING_DEMO_PASSWORD` |
| `parking.staff` | Nhân viên cổng demo | `PARKING_DEMO_PASSWORD` |
| `admin` | Quản trị hệ thống Odoo | `PARKING_ADMIN_PASSWORD` |

```powershell
Select-String -LiteralPath .env -Pattern '^PARKING_DEMO_PASSWORD='
```

## Chức năng

- Nhận xe theo biển số, phát mã vé bằng Odoo Sequence và tự ghi phí tại thời điểm vào. Phí mặc định 5.000 VNĐ/lượt.
- Tra vé theo biển số hoặc mã vé, xác nhận đã thu tiền mặt hay chuyển khoản, hoàn tất vé và trả lại chỗ trong cùng giao dịch.
- Quản lý hồ sơ sinh viên liên kết Contacts, xe máy, khu vực, nhân viên liên kết Employees và bảng giá. Quản trị viên có thể hủy vé đang gửi kèm lý do.
- Dashboard OWL, báo cáo doanh thu và lượt gửi bằng Pivot/Graph/List, phiếu gửi xe QWeb in từ trình duyệt. Có thể lập hóa đơn nháp khi Odoo Invoicing đã được cấu hình.
- Dữ liệu trình diễn gồm 100 sinh viên, 120 xe, 3 khu vực, 5 nhân viên, 500 lượt gửi và 2 vai trò đăng nhập.

## Tài liệu và cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `addons/uth_parking/` | Models, wizards, giao diện Odoo, ACL, dữ liệu, OWL/SCSS, báo cáo và bộ test |
| `config/` | Cấu hình Odoo |
| `scripts/` | Tạo cấu hình cục bộ, khởi tạo/seed và kiểm thử đồng thời |
| `screenshots/` | Ảnh chụp trình duyệt từ ứng dụng |
| `docs/` | [Cài đặt và sao lưu](docs/installation.md), [kiến trúc](docs/architecture.md), [dữ liệu](docs/database.md), [nghiệp vụ](docs/business-process.md), [sử dụng](docs/user-guide.md), [kiểm thử](docs/test-report.md) |

Phạm vi hiện tại là một bãi xe máy dùng chung với các khu A/B/C. Các giao dịch chuyển khoản được nhân viên xác nhận thủ công. Trước khi đưa vào vận hành thực tế, cần thiết lập tài khoản riêng, phân quyền và quy trình đối soát, sao lưu định kỳ.
