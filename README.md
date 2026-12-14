# UTH Smart Parking

Đề tài nghiên cứu và triển khai hệ thống quản lý bãi giữ xe máy UTH trên Odoo ERP. Ứng dụng `uth_parking` chạy trên Odoo Community 19 với PostgreSQL 16, phục vụ nhân viên tại cổng và quản trị viên bãi xe.

## Chạy trên Windows

Cài Git, mở Docker Desktop rồi clone từ [repo GitHub `dangkhangdung/uth-smart-parking`](https://github.com/dangkhangdung/uth-smart-parking). Repo công khai hỗ trợ clone qua HTTPS. Mở PowerShell tại nơi muốn lưu dự án. Xem [hướng dẫn cài đặt từ đầu](docs/installation.md) để biết cách chuẩn bị Docker, chọn dữ liệu mẫu và xử lý lỗi khi clone.

```powershell
git clone https://github.com/dangkhangdung/uth-smart-parking.git
Set-Location .\uth-smart-parking
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
docker compose up -d
docker compose ps -a
```

Chờ `init` hiện `Exited (0)` và `odoo` hiện `healthy`. Mở [trang đăng nhập](http://localhost:8069/web/login) và dùng `admin` với giá trị `PARKING_ADMIN_PASSWORD` trong `.env` vừa tạo. Odoo sẽ mở trang **Tổng quan**.

Xem [hướng dẫn sử dụng](docs/user-guide.md) để thử xe vào, xe ra và đối chiếu khoản thu **5.000 VNĐ**. Dùng `docker compose stop` để tắt hệ thống và giữ dữ liệu.

## Chức năng

- Nhận xe theo biển số, phát mã vé bằng Odoo Sequence và ghi phí cố định 5.000 VNĐ/lượt vào vé mới.
- Tra vé theo biển số hoặc mã vé, xác nhận đã thu tiền mặt hay chuyển khoản, hoàn tất vé và trả lại chỗ trong cùng giao dịch.
- Quản lý xe máy theo biển số, hãng, dòng xe và màu. Quản lý khu vực và nhân viên liên kết Employees. Tài khoản vận hành có thể xem mức phí và hủy vé đang gửi kèm lý do.
- Dashboard OWL, báo cáo doanh thu và lượt gửi bằng Pivot/Graph/List, phiếu gửi xe QWeb in từ trình duyệt.
- Để nạp 120 xe, 500 lượt gửi và hai tài khoản mẫu, đặt `PARKING_SEED_DEMO=1` trước khi khởi tạo môi trường trình diễn.
- Tổng quan, báo cáo và lịch sử giao dịch mặc định hiện nguồn **Vận hành**. Có thể xem riêng dữ liệu **Trình diễn**, **Chưa xác minh** hoặc **Mọi nguồn**. Sức chứa và số chỗ trống luôn tính tất cả vé đang gửi để khớp luồng Xe vào.

## Tài liệu và cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `addons/uth_parking/` | Models, wizards, giao diện Odoo, ACL, dữ liệu, OWL/SCSS, báo cáo và bộ test |
| `config/` | Cấu hình Odoo |
| `scripts/` | Tạo cấu hình cục bộ, khởi tạo/seed và kiểm thử đồng thời |
| `screenshots/` | Ảnh chụp trình duyệt từ ứng dụng |
| `docs/` | [Cài đặt và sao lưu](docs/installation.md), [kiến trúc](docs/architecture.md), [dữ liệu](docs/database.md), [nghiệp vụ](docs/business-process.md), [sử dụng](docs/user-guide.md) |

## Báo cáo và kiểm thử

| Tài liệu | Nội dung |
| --- | --- |
| [Báo cáo bàn giao](docs/test-report.md) | Kết quả trên bản clone mới, đối chiếu dữ liệu và lệnh chạy lại. Bắt đầu từ đây khi kiểm tra bản trên GitHub. |
| [Kiểm thử nền](TEST_REPORT.md) | Lỗi nghiệp vụ đã sửa, toàn vẹn dữ liệu và số đo Dashboard. |
| [Hồi quy V2](QA_REPORT_V2.md) | Gửi lặp, mất kết nối, tranh chấp, khởi động lại và dữ liệu số lượng lớn. |
| [Kiểm thử UI/UX](FINAL_QA_UIUX_REPORT.md) | Ảnh trước/sau, ma trận màn hình và giới hạn của đợt giao diện. |

Phạm vi hiện tại là một bãi xe máy dùng chung với các khu A/B/C. Các giao dịch chuyển khoản được nhân viên xác nhận thủ công. Trước khi đưa vào vận hành thực tế, cần thiết lập tài khoản riêng, phân quyền và quy trình đối soát, sao lưu định kỳ.
