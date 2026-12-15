# Báo cáo kiểm thử bàn giao UTH Smart Parking

**Ngày kiểm thử** 13/12/2026, giờ Việt Nam. **Mã nguồn** `446acb3` trên nhánh `main` của `dangkhangdung/uth_parking_test`, với addon `uth_parking` từ commit `bc7e21e`. **Môi trường** Windows, Docker Compose, Odoo Community 19.0-20261203, PostgreSQL 16.16 và Chrome qua Playwright.

Luồng trình duyệt chạy trên Compose project `uth-parking-docs-qa` ở cổng `8073` với database demo riêng. Bộ ORM và thử số lượng lớn chạy trên database trống `uth_parking_v2_batch`. Dữ liệu thử được giữ trong QA hoặc hoàn tác theo từng bài. Bản vận hành ở cổng `8069` nằm ngoài đợt bàn giao này.

## Kết quả trên bản bàn giao

| Mã | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
| --- | --- | --- | --- |
| REL-01 | Clone repo, tạo cấu hình riêng và khởi động Odoo | Clone thành công. `setup.ps1` tạo `.env`, `init` thoát mã 0 và cả `db` lẫn `odoo` báo `healthy`. | PASS |
| REL-02 | Cài addon trên database trống và chạy bộ ORM | 20 bài, 0 thất bại, 0 lỗi. Bộ bài bao phủ biển số, vé, phí, sức chứa, hãng và dòng xe, báo cáo, lịch sử tài khoản, phân quyền và lỗi OdooBot. | PASS |
| REL-03 | Quản trị viên và bảo vệ vào Dashboard theo quyền | `admin` mở được Quản lý tài khoản. `parking.staff` mở được báo cáo doanh thu và lượt gửi. Bộ ORM xác nhận bảo vệ bị chặn khi quản lý tài khoản hoặc tự đổi nhóm. | PASS |
| REL-04 | Cấp năm tài khoản bảo vệ | Chạy `scripts/provision_guards.py` trên QA và tạo đủ `baove01` đến `baove05`. | PASS |
| REL-05 | Thu đúng 5.000 VNĐ một lần cho lượt đã trả xe | Chrome nhận xe, tra mã vé, thu tiền mặt và mở lịch sử giao dịch. Tra lại vé nhận thông báo đã hoàn tất. PostgreSQL đối chiếu đúng một khoản thu 5.000 VNĐ. | PASS |
| REL-06 | Màn hình vận hành dùng được trên bốn kích thước | 12 màn hình quản trị × 4 viewport, tổng 48 lượt mở. Mục đang chọn hiển thị đúng. Không phát hiện tràn toàn trang, lỗi JavaScript hoặc HTTP 404/500 trong lượt quét. | PASS |
| REL-07 | Bảo vệ tải lại và đăng xuất được | Tải lại lịch sử giao dịch vẫn mở được danh sách. Nút Đăng xuất đưa người dùng về trang đăng nhập. | PASS |
| REL-08 | Hai phiên tranh chỗ, trả cùng vé hoặc nhận cùng xe chỉ ghi một lượt | `scripts/concurrency_qa.py` chạy cả ba tình huống. Mỗi cặp chỉ có một yêu cầu thành công. Ràng buộc vé, khoản thu và sức chứa đạt. | PASS |
| REL-09 | Đối chiếu 100/500/1.000 lượt với PostgreSQL, Dashboard và báo cáo | Cả ba mốc khớp kết quả bên dưới. Ca cùng phút và qua nửa đêm ghi đúng ngày theo giờ Việt Nam. Còn 0 vé và 0 thanh toán sau khi script hoàn tác. | PASS |
| REL-10 | Cập nhật addon và khôi phục thử bản sao PostgreSQL | Cập nhật module trên database QA thành công. Bản khôi phục khớp nguồn tại thời điểm sao lưu, gồm 505 vé, 491 giao dịch và tổng thu 2.455.000 VNĐ. | PASS |
| REL-11 | Thử thiết bị thật, tải HTTP giờ cao điểm và tích hợp bên ngoài | Chưa chạy tải nhiều người dùng đồng thời theo lưu lượng thật, thiết bị vật lý, email đặt lại mật khẩu, passkey, máy in, khôi phục tệp đính kèm hoặc hạch toán đầy đủ trong đợt này. | NOT TESTED |

### Đối chiếu dữ liệu nghiệp vụ

| Lượt vào | Lượt ra đã trả tiền | Xe đang gửi | Doanh thu |
| ---: | ---: | ---: | ---: |
| 100 | 70 | 30 | 350.000 VNĐ |
| 500 | 350 | 150 | 1.750.000 VNĐ |
| 1.000 | 700 | 300 | 3.500.000 VNĐ |

Ba mốc tích lũy chạy trên cùng database thử. Script đối chiếu mã vé, sức chứa, số tiền, phương thức, người thu, giờ thu và nhóm doanh thu ngày, tháng, năm. Ca bổ sung 23:59 → 00:01 tính 2 phút và ghi doanh thu theo ngày trả xe. Bài số lượng lớn chạy trong 11,9 giây qua ORM cục bộ.

## Sửa lỗi, bằng chứng và phạm vi

- **Lỗi đăng nhập bảo vệ do OdooBot.** Trước khi sửa, mật khẩu hợp lệ nhưng bước chào mừng cố mở kênh Thảo luận và bị Record Rule từ chối. `models/navigation.py` bỏ bước chào mừng cho tài khoản vận hành bị giới hạn. Bộ ORM xác nhận tài khoản có kênh OdooBot cũ vẫn khởi động được web client và tiếp tục bị chặn đọc kênh.
- **Phân quyền bản bàn giao.** Bảo vệ và quản trị dùng chung nghiệp vụ bãi xe và báo cáo. Quản lý tài khoản, nhật ký quản trị và cấu hình kỹ thuật được giới hạn theo vai trò. Kết quả quyền trong báo cáo cũ áp dụng cho phiên bản được thử ở mỗi đợt.
- **Ảnh đối chiếu điều hướng.** [Dashboard cũ](../screenshots/navigation-qa/tong-quan-truoc-1366.png) · [Dashboard có sidebar](../screenshots/navigation-qa/tong-quan-sau-1366.png) · [Sidebar mobile](../screenshots/navigation-qa/menu-uth-sau-390.png) · [Xe vào mobile](../screenshots/navigation-qa/xe-vao-sau-390.png). Đây là ảnh của đợt giao diện trước.
- **Phạm vi chạy lại.** Chrome mở Tổng quan, Xe vào, Xe ra, khu vực, vé, phương tiện, lịch sử giao dịch, doanh thu, lượt gửi, đổi mật khẩu, quản lý tài khoản và nhân viên tại 1920×1080, 1366×768, 1024×768 và 390×844. Đợt này đăng nhập bằng `admin` và `parking.staff`. Việc tạo năm tài khoản bảo vệ là phép thử riêng.

## Kiểm định ngày 15/12/2026

Kiểm thử trên Odoo Community 19 và PostgreSQL 16 trong các môi trường QA riêng. Bộ ORM đạt 42/42 bài. Playwright đạt 20/20 nhóm luồng và 10/10 tổ hợp vai trò–độ phân giải. Script đồng thời đạt 10/10 tình huống. Bài 1.000 lượt vào, 700 lượt ra xác nhận còn 300 xe và doanh thu 3.500.000 VNĐ.

- **Báo cáo.** Lịch sử thanh toán giữ nguồn và kỳ 7, 30 hoặc 90 ngày khi mở từ Dashboard. Bộ lọc doanh thu được lưu riêng theo tài khoản. Chrome đối chiếu hai bản Excel theo kỳ và nguồn, gồm tiêu đề cột, nhóm tháng, số dòng, tiền mặt, chuyển khoản và tổng cộng.
- **Cài đặt và nâng cấp.** Compose khởi động thành công trên database mới với dữ liệu trình diễn được bật chủ động. Bản sao lịch sử nâng cấp giữ nguyên 502 vé và 490 khoản thu. Phép thử khôi phục đọc được tệp đính kèm từ filestore sau khi cập nhật module.
- **Phạm vi.** Máy in vật lý và tải HTTP theo lưu lượng thực tế chưa được kiểm thử. Bản Docker vận hành trên cổng 8069 được đối chiếu ở chế độ chỉ đọc.

## Tái hiện kiểm thử từ bản clone

Hoàn thành bước tạo `.env` trong [hướng dẫn cài đặt](installation.md). Dùng Compose project QA mới, cổng localhost riêng và mật khẩu demo dành riêng cho QA. Bật `PARKING_SEED_DEMO=1` để khởi tạo tài khoản mẫu. Script đồng thời kiểm tra cổng do Docker công bố trước khi tạo giao dịch thử.

```powershell
$env:PARKING_PORT = '8071'
$env:PARKING_SEED_DEMO = '1'
$env:PARKING_QA_COMPOSE_PROJECT = 'uth-parking-qa'
$env:PARKING_QA_URL = 'http://127.0.0.1:8071'
docker compose -p uth-parking-qa up -d
docker compose -p uth-parking-qa ps -a
```

Khi `odoo` báo `healthy`, mở `http://localhost:8071/web/login` và làm theo [bài thử một lượt gửi xe](user-guide.md#thử-một-lượt-gửi-xe). Chạy `python -X utf8 scripts/concurrency_qa.py` từ thư mục gốc để kiểm thử 10 tình huống đồng thời và gửi lại yêu cầu. Dữ liệu thử được giữ lại để đối chiếu kết quả.

Bộ ORM và bài số lượng lớn dùng database riêng `uth_parking_v2_batch`. Hai bảng vé và thanh toán của database này cần trống trước khi chạy batch. Nếu database thử đã cài addon, dùng `-u uth_parking` thay cho `-i uth_parking` khi muốn chạy lại bộ ORM.

```powershell
docker compose -p uth-parking-qa run --rm --no-deps odoo odoo -d uth_parking_v2_batch '--db-filter=^uth_parking_v2_batch$' -i uth_parking --without-demo=True --test-enable --test-tags /uth_parking --stop-after-init --http-port=8080
Get-Content -LiteralPath scripts/qa_volume_v2.py | docker compose -p uth-parking-qa run --rm --no-deps -T odoo odoo shell -d uth_parking_v2_batch '--db-filter=^uth_parking_v2_batch$' --no-http
docker compose -p uth-parking-qa stop
Remove-Item Env:PARKING_PORT, Env:PARKING_SEED_DEMO, Env:PARKING_QA_COMPOSE_PROJECT, Env:PARKING_QA_URL
```

## Báo cáo theo từng đợt

- [TEST_REPORT.md](../TEST_REPORT.md) ghi kiểm thử nền, lỗi nghiệp vụ, toàn vẹn dữ liệu và số đo Dashboard.
- [QA_REPORT_V2.md](../QA_REPORT_V2.md) ghi kiểm thử hồi quy, gửi lặp, mất kết nối, tranh chấp và đối chiếu số lượng lớn.
- [FINAL_QA_UIUX_REPORT.md](../FINAL_QA_UIUX_REPORT.md) ghi ảnh trước và sau, ma trận độ phân giải và giới hạn của đợt giao diện.
