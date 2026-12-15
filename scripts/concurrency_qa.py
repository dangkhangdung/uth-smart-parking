"""Run concurrent parking operations against a separate local QA Compose project."""

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from pathlib import Path
from secrets import randbelow, token_hex
from threading import Barrier
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
DATABASE = "uth_parking"


def qa_settings():
    target = os.environ.get("PARKING_QA_URL", "")
    match = re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):([1-9][0-9]{0,4})/?", target)
    port = int(match[1]) if match else 0
    if not port or port == 8069 or port > 65535:
        raise RuntimeError("Đặt PARKING_QA_URL thành địa chỉ localhost có cổng QA riêng, khác 8069.")

    project = os.environ.get("PARKING_QA_COMPOSE_PROJECT", "")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", project) or not {"qa", "candidate"}.intersection(project.split("-")):
        raise RuntimeError("Đặt PARKING_QA_COMPOSE_PROJECT thành tên Compose project thử có thành phần qa hoặc candidate.")
    try:
        binding = subprocess.run(
            ["docker", "compose", "-p", project, "port", "odoo", "8069"],
            cwd=ROOT, capture_output=True, text=True, check=True, timeout=15,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise RuntimeError("Không kiểm tra được cổng của Compose project QA. Kiểm tra Docker và trạng thái odoo.") from error

    if binding != f"127.0.0.1:{port}":
        raise RuntimeError("PARKING_QA_URL không trùng cổng localhost của Compose project QA đã chọn.")

    password = os.environ.get("PARKING_DEMO_PASSWORD")
    env_file = ROOT / ".env"
    if not password and env_file.is_file():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "PARKING_DEMO_PASSWORD":
                password = value.strip().strip("'\"")
                break
    if not password:
        raise RuntimeError("Thiếu PARKING_DEMO_PASSWORD trong biến môi trường hoặc tệp .env.")
    return f"http://127.0.0.1:{port}", password


class Rpc:
    def __init__(self, url, login, password):
        self.url = url
        self.opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))
        response = self.request(
            "/web/session/authenticate", {"db": DATABASE, "login": login, "password": password},
        )
        if not (response.get("result") or {}).get("uid"):
            raise RuntimeError(f"Không đăng nhập được {login}. Hãy kiểm tra dữ liệu demo và mật khẩu QA.")

    def request(self, path, params):
        data = json.dumps({"jsonrpc": "2.0", "method": "call", "params": params, "id": 1}).encode()
        request = Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        with self.opener.open(request, timeout=45) as connection:
            return json.load(connection)

    def raw(self, model, method, args, **kwargs):
        return self.request(f"/web/dataset/call_kw/{model}/{method}", {
            "model": model, "method": method, "args": args, "kwargs": kwargs,
        })

    def call(self, model, method, args, **kwargs):
        return result(self.raw(model, method, args, **kwargs))


def error_message(reply):
    return reply.get("error", {}).get("data", {}).get("message", "Phản hồi RPC không có kết quả")


def result(reply):
    assert "result" in reply, error_message(reply)
    return reply["result"]


def simultaneously(first, second):
    gate = Barrier(2)

    def run(action):
        gate.wait(timeout=10)
        return action()

    with ThreadPoolExecutor(max_workers=2) as workers:
        return list(workers.map(run, (first, second)))


def assert_single_winner(replies, *expected_errors):
    assert sum("result" in reply for reply in replies) == 1, replies
    failure = next(error_message(reply) for reply in replies if "error" in reply)
    assert any(message in failure.casefold() for message in expected_errors), failure


class ParkingRaceQA:
    def __init__(self, url, password):
        self.staff = Rpc(url, "parking.staff", password)
        self.manager = Rpc(url, "parking.manager", password)
        self.staff_session = Rpc(url, "parking.staff", password)
        self.generated_plates = set()

    def zone(self, capacity=3):
        code = "QA-" + token_hex(4).upper()
        return self.manager.call("parking.zone", "create", [{"code": code, "name": code, "capacity": capacity}])

    def new_plate(self):
        while True:
            plate = f"73T1{randbelow(90000) + 10000:05d}"
            if plate not in self.generated_plates and self.vehicle_count(plate) == 0:
                self.generated_plates.add(plate)
                return plate

    def vehicle_count(self, plate):
        return self.manager.call("parking.vehicle", "search_count", [[["plate", "=", plate]]],
                                 context={"active_test": False})

    @staticmethod
    def prepare_entry(actor, plate, zone):
        return actor.call("parking.gate.in", "create", [{"plate": plate, "zone_id": zone}])

    @staticmethod
    def enter(actor, wizard):
        return actor.raw("parking.gate.in", "action_confirm", [[wizard]])

    @staticmethod
    def prepare_exit(actor, query):
        wizard = actor.call("parking.gate.out", "create", [{"query": query}])
        actor.call("parking.gate.out", "action_find", [[wizard]])
        actor.call("parking.gate.out", "write", [[wizard], {"method": "cash", "received": True}])
        return wizard

    @staticmethod
    def leave(actor, wizard):
        return actor.raw("parking.gate.out", "action_confirm", [[wizard]])

    def create_ticket(self, plate, zone):
        result(self.enter(self.staff, self.prepare_entry(self.staff, plate, zone)))
        records = self.tickets(plate)
        assert len(records) == 1 and records[0]["state"] == "parked", records
        return records[0]

    def tickets(self, plate):
        return self.manager.call("parking.ticket", "search_read", [[["plate", "=", plate]]],
                                 fields=["name", "state", "zone_id", "entry_at", "exit_at"])

    def payments(self, ticket):
        return self.manager.call("parking.payment", "search_read", [[["ticket_id", "=", ticket]]],
                                 fields=["amount", "paid_at"])

    def assert_zone(self, zone, parked):
        row = self.manager.call(
            "parking.zone", "read", [[zone]], fields=["capacity", "parked_count", "free_count", "active"],
        )[0]
        assert row["parked_count"] == parked and row["capacity"] - parked == row["free_count"] >= 0, row
        return row

    def last_slot(self):
        zone = self.zone(1)
        staff_plate, manager_plate = self.new_plate(), self.new_plate()
        first = self.prepare_entry(self.staff, staff_plate, zone)
        second = self.prepare_entry(self.manager, manager_plate, zone)
        replies = simultaneously(lambda: self.enter(self.staff, first), lambda: self.enter(self.manager, second))
        assert_single_winner(replies, "đã đầy", "không còn chỗ")
        self.assert_zone(zone, 1)
        assert len(self.tickets(staff_plate) + self.tickets(manager_plate)) == 1

    def same_ticket(self):
        zone, plate = self.zone(), self.new_plate()
        ticket = self.create_ticket(plate, zone)
        first = self.prepare_exit(self.staff, plate)
        second = self.prepare_exit(self.manager, ticket["name"])
        replies = simultaneously(lambda: self.leave(self.staff, first), lambda: self.leave(self.manager, second))
        assert_single_winner(replies, "đã hoàn tất", "đã trả", "không tìm thấy")
        updated = self.tickets(plate)[0]
        payments = self.payments(ticket["id"])
        assert updated["state"] == "done" and len(payments) == 1 and payments[0]["amount"] == 5000
        assert updated["entry_at"] <= updated["exit_at"] == payments[0]["paid_at"]
        self.assert_zone(zone, 0)

    def same_plate(self, *, same_zone, registered):
        first_zone = self.zone()
        second_zone = first_zone if same_zone else self.zone()
        plate = self.new_plate()
        if registered:
            self.manager.call("parking.vehicle", "create", [{"plate": plate}])
        first = self.prepare_entry(self.staff, plate, first_zone)
        second = self.prepare_entry(self.manager, plate, second_zone)
        replies = simultaneously(lambda: self.enter(self.staff, first), lambda: self.enter(self.manager, second))
        assert_single_winner(replies, "đã có vé", "đang gửi", "vừa được nhân viên khác xử lý")
        records = self.tickets(plate)
        assert len(records) == 1 and records[0]["state"] == "parked", records
        assert self.vehicle_count(plate) == 1
        for zone in {first_zone, second_zone}:
            self.assert_zone(zone, int(zone == records[0]["zone_id"][0]))

    def duplicate_vehicle(self):
        plate = self.new_plate()
        replies = simultaneously(
            lambda: self.staff.raw("parking.vehicle", "create", [{"plate": plate}]),
            lambda: self.manager.raw("parking.vehicle", "create", [{"plate": plate.lower()}]),
        )
        assert_single_winner(replies, "biển số xe đã tồn tại", "phải duy nhất")
        assert self.vehicle_count(plate) == 1

    def cancel_and_exit(self):
        zone, plate = self.zone(), self.new_plate()
        ticket = self.create_ticket(plate, zone)
        cancel = self.staff.call("parking.gate.cancel", "create", [{
            "ticket_id": ticket["id"], "reason": "Kiểm thử hủy và trả cùng một vé",
        }])
        checkout = self.prepare_exit(self.manager, plate)
        replies = simultaneously(
            lambda: self.staff.raw("parking.gate.cancel", "action_confirm", [[cancel]]),
            lambda: self.leave(self.manager, checkout),
        )
        assert_single_winner(replies, "đã hoàn tất", "đã hủy", "đã trả", "không tìm thấy")
        updated = self.tickets(plate)[0]
        payments = self.payments(ticket["id"])
        assert updated["state"] in {"done", "cancelled"}
        assert [payment["amount"] for payment in payments] == ([5000] if updated["state"] == "done" else [])
        self.assert_zone(zone, 0)

    def shrink_and_enter(self):
        zone, plate = self.zone(2), self.new_plate()
        self.create_ticket(self.new_plate(), zone)
        entry = self.prepare_entry(self.staff, plate, zone)
        replies = simultaneously(
            lambda: self.enter(self.staff, entry),
            lambda: self.manager.raw("parking.zone", "write", [[zone], {"capacity": 1}]),
        )
        assert_single_winner(replies, "đã đầy", "không còn chỗ", "sức chứa mới thấp hơn")
        parked = 1 + len(self.tickets(plate))
        assert self.assert_zone(zone, parked)["capacity"] == parked

    def archive_and_enter(self):
        zone, plate = self.zone(), self.new_plate()
        entry = self.prepare_entry(self.staff, plate, zone)
        replies = simultaneously(
            lambda: self.enter(self.staff, entry),
            lambda: self.manager.raw("parking.zone", "write", [[zone], {"active": False}]),
        )
        assert_single_winner(replies, "đang gửi", "ngừng hoạt động", "không hoạt động", "lưu trữ", "không hợp lệ")
        parked = len(self.tickets(plate))
        assert self.assert_zone(zone, parked)["active"] == bool(parked)

    @staticmethod
    def assert_single_confirmation(replies):
        notices = [reply["result"]["params"]["type"] for reply in replies if "result" in reply]
        assert notices.count("success") == 1, replies
        if len(notices) == 2:
            assert sorted(notices) == ["success", "warning"], replies
        else:
            rejected = next(reply for reply in replies if "error" in reply)
            assert rejected["error"]["data"]["name"] == "odoo.exceptions.UserError", rejected
            assert "đang được xử lý" in error_message(rejected), rejected

    def replay_wizard(self):
        zone, plate = self.zone(), self.new_plate()
        entry = self.prepare_entry(self.staff, plate, zone)
        replies = simultaneously(lambda: self.enter(self.staff, entry), lambda: self.enter(self.staff_session, entry))
        self.assert_single_confirmation(replies)
        assert len(self.tickets(plate)) == 1

        checkout = self.prepare_exit(self.staff, plate)
        replies = simultaneously(
            lambda: self.leave(self.staff, checkout), lambda: self.leave(self.staff_session, checkout),
        )
        self.assert_single_confirmation(replies)
        replay = result(self.enter(self.staff, entry))["params"]
        assert replay["type"] == "warning" and "đã trả xe" in replay["message"].casefold(), replay

        records = self.tickets(plate)
        assert len(records) == 1 and records[0]["state"] == "done"
        assert [payment["amount"] for payment in self.payments(records[0]["id"])] == [5000]
        self.assert_zone(zone, 0)

    def cases(self):
        return [
            ("C01 Tranh chỗ cuối", self.last_slot),
            ("C02 Trả cùng một vé bằng biển số và mã vé", self.same_ticket),
            ("C03 Nhận cùng xe đã đăng ký ở hai khu vực", lambda: self.same_plate(same_zone=False, registered=True)),
            ("C04 Nhận cùng xe mới trong một khu vực", lambda: self.same_plate(same_zone=True, registered=False)),
            ("C05 Nhận cùng xe mới ở hai khu vực", lambda: self.same_plate(same_zone=False, registered=False)),
            ("C06 Tạo đồng thời hai hồ sơ cùng biển số", self.duplicate_vehicle),
            ("C07 Hủy và thu tiền cùng một vé", self.cancel_and_exit),
            ("C08 Giảm sức chứa khi đang nhận xe", self.shrink_and_enter),
            ("C09 Lưu trữ khu vực khi đang nhận xe", self.archive_and_enter),
            ("C10 Xác nhận lặp biểu mẫu Xe vào và Xe ra", self.replay_wizard),
        ]


def main():
    if not __debug__:
        raise RuntimeError("Chạy Python với kết quả kiểm tra assert được bật.")
    qa = ParkingRaceQA(*qa_settings())
    failures = 0
    for name, check in qa.cases():
        try:
            check()
        except Exception as error:
            failures += 1
            detail = next(iter(str(error).splitlines()), "Trạng thái khác mong đợi")[:240]
            print(f"FAIL {name} ({type(error).__name__}) — {detail}", flush=True)
        else:
            print(f"PASS {name}", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
