# Cài đặt và vận hành

## Chuẩn bị

1. Cài [Docker Desktop cho Windows](https://docs.docker.com/desktop/setup/install/windows-install/) với WSL 2 theo hướng dẫn của Docker. Mở Docker Desktop rồi chờ Docker Engine sẵn sàng.
2. Mở PowerShell trong thư mục `UTH-Smart-Parking`. Chạy `docker version`, `docker compose version` và `git --version` để kiểm tra môi trường. Nếu cổng 8069 đã có dịch vụ khác, chọn cổng trống bằng `PARKING_PORT` trong `.env`.
3. Chạy `powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1` để tạo `.env` với mật khẩu ngẫu nhiên. Trên nền tảng khác, sao chép `.env.example` sang `.env` rồi tự đặt ba mật khẩu mạnh. Để bắt đầu với bãi trống, để trống `PARKING_DEMO_PASSWORD` trước khi chạy lần đầu.
4. Chạy `docker compose up -d`. Lần đầu Docker tải image, tạo database, cài module và nạp tiếng Việt. Service `init` thoát với mã 0 sau khi hoàn tất. Service `odoo` được mở sau bước này.
5. Vào [http://localhost:8069](http://localhost:8069) và đăng nhập theo [README](../README.md). PostgreSQL dùng mạng nội bộ Compose.

## Cập nhật module

Sao lưu trước khi cập nhật. Các lệnh chạy từ thư mục dự án.

```powershell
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
