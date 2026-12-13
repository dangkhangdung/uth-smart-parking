# Cài đặt và vận hành UTH Smart Parking

Hướng dẫn này dùng PowerShell trên Windows. Docker Compose chạy Odoo Community 19 và PostgreSQL 16. Mỗi máy dùng database và cấu hình cục bộ riêng.

## 1. Nhận quyền truy cập và cài công cụ

1. Đăng nhập GitHub bằng tài khoản được mời và chấp nhận lời mời vào repo Private. Chủ repo thêm thành viên từ **Settings → Collaborators → Add people**. [Mở repo `uth_parking_test`](https://github.com/dangkhangdung/uth_parking_test) · [Cách gửi lời mời trên GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository)
2. Cài Git for Windows và mở lại PowerShell sau khi cài. [Tải Git for Windows](https://git-scm.com/install/windows)
3. Cài Docker Desktop với WSL 2 theo hướng dẫn của Docker, khởi động lại nếu được yêu cầu, rồi mở Docker Desktop. [Cài Docker Desktop trên Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
4. Chạy các lệnh dưới đây. `docker version` cần hiển thị cả **Client** và **Server**.

   ```powershell
   git --version
   docker version
   docker compose version
   ```

## 2. Clone repo

Mở PowerShell và chuyển tới nơi bạn muốn lưu dự án. Ví dụ lưu trong **Downloads**.

```powershell
Set-Location (Join-Path $env:USERPROFILE 'Downloads')
git clone https://github.com/dangkhangdung/uth_parking_test.git
Set-Location .\uth_parking_test
Get-ChildItem -Name
```

Nếu Git mở trình duyệt xác thực, dùng tài khoản đã chấp nhận lời mời. Bản clone có `docker-compose.yml`, `addons` và `scripts` ngay trong thư mục gốc. Chạy các lệnh tiếp theo tại thư mục có `docker-compose.yml`. [Hướng dẫn clone của GitHub](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)

Nếu thư mục cùng tên đã tồn tại, dùng `git remote -v` để kiểm tra bản clone có `origin` trỏ tới `dangkhangdung/uth_parking_test`. Nếu đó là bản cũ hoặc dự án khác, clone bằng tên khác, ví dụ `git clone https://github.com/dangkhangdung/uth_parking_test.git uth_parking_local`, rồi chuyển vào `uth_parking_local`.

## 3. Tạo file cấu hình

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
Test-Path -LiteralPath .env
```

`True` xác nhận `.env` đã có. Script sinh mật khẩu ngẫu nhiên riêng cho máy này và giữ nguyên file nếu đã tồn tại. Dùng `notepad .env` hoặc VS Code để mở file. Giữ `.env` trên máy và cấp mật khẩu cho người dùng qua kênh riêng.

| Biến | Dùng để làm gì |
| --- | --- |
| `POSTGRES_PASSWORD` | Odoo dùng để kết nối PostgreSQL. |
| `PARKING_ADMIN_PASSWORD` | Mật khẩu ban đầu của tài khoản Odoo `admin`. |
| `PARKING_DEMO_PASSWORD` | Mật khẩu của hai tài khoản mẫu và tùy chọn nạp dữ liệu trình diễn. |
| `PARKING_PORT` | Cổng truy cập Odoo, mặc định `8069`. |

Script mặc định bật dữ liệu trình diễn với 120 xe và 500 lượt gửi. Để bắt đầu với bãi trống, sửa dòng thành `PARKING_DEMO_PASSWORD=` **trước khi chạy lần đầu**. Ba khu A, B và C vẫn được tạo. GitHub cung cấp mã nguồn. Database, tài khoản cục bộ và logo đã cấu hình trong Odoo thuộc môi trường trên từng máy.

## 4. Chạy Odoo lần đầu

```powershell
docker compose up -d
docker compose ps -a
```

Lần đầu có thể mất vài phút để tải image, cài addon và nạp tiếng Việt. `init` hiện `Exited (0)` khi cài thành công. Khi cả `db` và `odoo` báo `healthy`, mở [trang đăng nhập](http://localhost:8069/web/login). Nếu đổi `PARKING_PORT`, mở cùng đường dẫn với cổng đã chọn.

Để xem tiến độ, chạy `docker compose logs -f init odoo`. Nhấn `Ctrl+C` để thoát phần xem log. Container vẫn tiếp tục chạy.

## 5. Đăng nhập và tạo tài khoản bảo vệ

| Tên đăng nhập | Vai trò | Mật khẩu |
| --- | --- | --- |
| `admin` | Quản trị viên hệ thống và bãi xe | Giá trị `PARKING_ADMIN_PASSWORD` khi database mới được khởi tạo. |
| `parking.manager` | Quản trị bãi xe mẫu | Giá trị `PARKING_DEMO_PASSWORD`, nếu đã nạp dữ liệu mẫu. |
| `parking.staff` | Bảo vệ mẫu | Giá trị `PARKING_DEMO_PASSWORD`, nếu đã nạp dữ liệu mẫu. |
| `baove01` đến `baove05` | Tài khoản bảo vệ có thể cấp riêng | Mật khẩu được tạo hoặc cấp trên database này. |

Đăng nhập lần đầu bằng `admin`. Để thêm bảo vệ, vào **Cấu hình → Quản lý tài khoản → Tạo tài khoản bảo vệ**. Ghi lại mật khẩu tạm thời khi Odoo hiển thị. Để cấp cả năm tài khoản `baove01` đến `baove05`, có thể chạy lệnh sau. Script chỉ cấp mật khẩu cho tài khoản mới tạo.

```powershell
docker compose run --rm --no-deps odoo bash -ec '/entrypoint.sh odoo shell -d uth_parking --no-http < /opt/parking/provision_guards.py'
```

Làm theo [bài thử một lượt gửi xe](user-guide.md#thử-một-lượt-gửi-xe) để kiểm tra xe vào, xe ra và khoản thu 5.000 VNĐ.

## 6. Bật, tắt và xử lý lỗi

Mở Docker Desktop trước. Chạy `docker compose up -d` để bật hoặc `docker compose stop` để tắt. PostgreSQL và filestore vẫn nằm trong volume. Lệnh `docker compose down -v` xóa các volume, bao gồm dữ liệu bãi xe trên máy.

| Hiện tượng | Cách xử lý |
| --- | --- |
| Git báo `Repository not found` | Kiểm tra tên repo và tài khoản GitHub. Mở repo trên trình duyệt để kiểm tra đã nhận quyền. |
| PowerShell không nhận `git` hoặc `docker` | Cài công cụ rồi mở cửa sổ PowerShell mới. Nếu Docker báo không kết nối được Server, mở Docker Desktop và chờ Engine. |
| `no configuration file provided` | Chuyển đến thư mục có `docker-compose.yml`. |
| Compose báo chưa đặt `POSTGRES_PASSWORD` | Kiểm tra `.env` nằm cùng cấp `docker-compose.yml`, rồi chạy lại bước tạo cấu hình. |
| Cổng 8069 đang bận | Chọn cổng trống, ví dụ đặt `PARKING_PORT=8070`, chạy lại Compose rồi mở `http://localhost:8070/web/login`. |
| `init` thoát với mã khác 0 | Xem `docker compose logs --tail 100 init db`. Nếu vừa đổi tên thư mục, mở PowerShell tại vị trí mới và chạy `docker compose up -d` để Compose cập nhật đường dẫn gắn mã nguồn. |
| Odoo đang `starting` hoặc trình duyệt chưa kết nối được | Chờ thêm rồi chạy `docker compose ps -a` và `docker compose logs --tail 60 odoo`. `init` thoát với mã 0 là bình thường. |
| Sai mật khẩu | Kiểm tra đúng tài khoản và đúng cổng của bản cài cục bộ. Nếu đã đổi mật khẩu trong Odoo, dùng mật khẩu hiện tại. Sửa `.env` sau khi đã khởi tạo database không đổi mật khẩu trong Odoo. |

## Checklist trước khi bàn giao cho nhóm

- Chủ repo mời từng tài khoản GitHub. Thành viên chấp nhận lời mời trước khi clone.
- Trong VS Code, dùng **File → Open Folder** rồi chọn thư mục có `README.md` và `docker-compose.yml`. Mở Terminal tích hợp tại thư mục đó.
- Kiểm tra `init` kết thúc mã 0 và cả Odoo lẫn PostgreSQL báo `healthy`. Sau đó đăng nhập bằng tài khoản cục bộ.
- Thử một lượt xe vào và xe ra trên bản của mình. Đối chiếu 5.000 VNĐ trong Lịch sử giao dịch.
- Nếu gặp lỗi, gửi lệnh đã chạy, thông báo lỗi và kết quả `docker compose ps -a` cho nhóm. Che mật khẩu và giá trị trong `.env` trước khi gửi ảnh hoặc log.
- Xem [báo cáo kiểm thử bàn giao](test-report.md) để biết các tình huống đã kiểm tra và cách chạy lại trên môi trường riêng.

## Cập nhật module

Sao lưu dữ liệu theo mục bên dưới trước khi lấy mã mới. Chạy các lệnh trong thư mục clone. Nếu Git báo nhánh đã rẽ hoặc có xung đột, xử lý thay đổi cục bộ trước khi cập nhật addon.

```powershell
git pull --ff-only origin main
docker compose stop odoo
docker compose run --rm --no-deps odoo odoo -d uth_parking -u uth_parking --stop-after-init --no-http
docker compose up -d
docker compose logs --tail 40 odoo
```

Seed kiểm tra dấu mốc trong database và chỉ chạy một lần. Mật khẩu tài khoản hiện có được đổi trong Odoo. Sửa mật khẩu seed trong `.env` sau lần nạp đầu tiên không đổi mật khẩu trong database.

## Sao lưu database và filestore

Dừng Odoo để lấy một cặp database và filestore nhất quán. Dùng thư mục sao lưu nằm ngoài Git và hạn chế quyền truy cập vì bản sao có dữ liệu cá nhân.

```powershell
$backup = Join-Path $env:LOCALAPPDATA ('uth-parking-backup-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $backup
docker compose stop odoo
docker compose exec -T db pg_dump -U odoo -d uth_parking -Fc -f /tmp/uth-parking.dump
docker compose cp db:/tmp/uth-parking.dump (Join-Path $backup 'uth-parking.dump')
docker compose cp odoo:/var/lib/odoo/filestore/uth_parking (Join-Path $backup 'filestore')
docker compose up -d
```

Dùng tên người dùng PostgreSQL đã đặt trong `.env` nếu khác `odoo`.

## Khôi phục thử vào database mới

Chọn tên database chưa tồn tại, ví dụ `uth_parking_restore`. Chạy lại trong môi trường localhost. Các lệnh dưới đây ghi bản sao vào database và thư mục filestore mới, độc lập với dữ liệu đang dùng.

```powershell
docker compose cp (Join-Path $backup 'uth-parking.dump') db:/tmp/uth-parking-restore.dump
docker compose exec -T db createdb -U odoo uth_parking_restore
if ($LASTEXITCODE -ne 0) { throw 'Tên database đã được sử dụng hoặc chưa thể tạo database.' }
docker compose exec -T db pg_restore -U odoo -d uth_parking_restore --exit-on-error /tmp/uth-parking-restore.dump
if ($LASTEXITCODE -ne 0) { throw 'Khôi phục database chưa hoàn tất.' }
docker compose cp (Join-Path $backup 'filestore') odoo:/var/lib/odoo/filestore/uth_parking_restore
docker compose exec -T -u root odoo chown -R odoo:odoo /var/lib/odoo/filestore/uth_parking_restore
docker compose run --rm --no-deps -p 127.0.0.1:8072:8069 odoo odoo -d uth_parking_restore '--db-filter=^uth_parking_restore$'
```

Mở [http://localhost:8072](http://localhost:8072) và đăng nhập bằng tài khoản của bản sao lưu. Kiểm tra vé gần nhất, số giao dịch, Dashboard và các tệp đính kèm. Nhấn Ctrl+C để dừng Odoo khôi phục. Dùng `docker compose stop` để tắt dịch vụ thường ngày và giữ dữ liệu trong volume.
