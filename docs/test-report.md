# Báo cáo kiểm thử

Kiểm tra ngày 12/12/2026 trên Windows 11, Docker Desktop với WSL 2, Odoo Community 19.0-20261203 và PostgreSQL 16.16. Sử dụng database trình diễn `uth_parking`, database ORM riêng và một Compose project QA trên cổng 8071 cho các bài thử có ghi dữ liệu.

| Phạm vi | Kết quả quan sát |
| --- | --- |
| Docker, Odoo, cập nhật module | PostgreSQL healthy, init thoát mã 0, Odoo mở cổng 8069. Chạy cập nhật `uth_parking` trên database thử và database trình diễn |
| Automated tests Odoo | 7 bài, 0 thất bại, 0 lỗi. Kiểm tra chuẩn hóa và trùng mã/biển số, xe vãng lai, phí, quyền, hủy vé, sức chứa, nhân viên, tiền mặt/chuyển khoản, tra vé theo hai cách và Dashboard |
| Hai phiên cùng tranh chỗ cuối | Một yêu cầu thành công, yêu cầu còn lại báo khu vực đầy. Còn đúng một vé đang gửi |
| Hai phiên trả cùng vé | Một yêu cầu thành công, vé có đúng một giao dịch 5.000 VNĐ, khu vực trả lại đúng một chỗ |
| Dữ liệu mẫu và khởi động lại | Trước và sau khi khởi động lại, giữ nguyên 100 sinh viên, 120 xe, 3 khu vực, 5 nhân sự, 500 vé, 12 xe đang gửi và 488 giao dịch tổng 2.440.000 VNĐ |
| Sao lưu PostgreSQL | Dùng `pg_dump` và `pg_restore` trên QA. Bản khôi phục giữ đúng 508 vé, 492 giao dịch và tổng thu 2.460.000 VNĐ của database QA tại thời điểm chạy |
| Quyền trên trình duyệt | Tài khoản quản lý và bảo vệ đều đăng nhập được. Chỉ quản lý thấy KPI và Pivot doanh thu. Bảo vệ xem được tình trạng chỗ, xe vào và tra vé xe ra |
| Luồng xe vào/ra trên Chrome | Bảo vệ nhận xe vãng lai, tra cứu theo biển số, xác nhận khoản chuyển 5.000 VNĐ qua hộp thoại và nhận thông báo hoàn tất. Form trả xe được làm mới cho lượt sau |
| Chrome qua Playwright | Dashboard với bố cục CSS thực, lọc 7 ngày và làm mới, giao diện 1440px và 970px, Pivot doanh thu, hồ sơ nhân sự và mẫu in QWeb HTML. Không có lỗi console hoặc JavaScript trong lượt kiểm tra giao diện cuối |
| Hóa đơn nháp | Trên QA, dùng tài khoản có quyền Invoicing để tạo nháp 5.000 VND từ một vé đã thu tiền. Tác vụ lặp lại mở cùng hóa đơn và doanh thu bãi xe giữ nguyên |
| Cú pháp và tài nguyên | Phân tích Python và XML thành công, kiểm tra cú pháp JavaScript và Compose thành công. Chrome tải bundle web và bundle in CSS sau khi sửa lỗi LibSass với đơn vị hỗn hợp |

## Chạy lại

Tại thư mục dự án, bật database, sau đó chạy tests trên database riêng. Đổi `-i` thành `-u` nếu database test đã được cài module.

```powershell
docker compose up -d db
docker compose run --rm --no-deps odoo odoo -d uth_parking_test '--db-filter=^uth_parking_test$' -i uth_parking --without-demo=True --test-enable --test-tags /uth_parking --stop-after-init --no-http
```

Kiểm thử đồng thời với hai phiên đã đăng nhập. Đợi [trang QA](http://localhost:8071) mở ổn định trước khi chạy script.

```powershell
$env:PARKING_PORT = '8071'
docker compose -p uth-parking-qa up -d
python -X utf8 scripts/concurrency_qa.py
docker compose -p uth-parking-qa stop
Remove-Item Env:PARKING_PORT
```

## Ảnh giao diện

- [Dashboard quản trị](../screenshots/dashboard-quan-ly.png)
- [Dashboard bảo vệ trên viewport tablet](../screenshots/tong-quan-bao-ve-tablet.png)
- [Màn hình xe vào](../screenshots/xe-vao.png)
- [Chi tiết xe ra](../screenshots/xe-ra.png)
- [Pivot doanh thu](../screenshots/bao-cao-doanh-thu.png)

Kiểm thử đồng thời dùng hai phiên tại localhost. Chưa đo tải theo lưu lượng thực tế của trường, thử trên tablet vật lý, xác minh khôi phục tệp đính kèm từ filestore hoặc xác nhận quy trình phát hành hóa đơn theo quy định kế toán của trường.
