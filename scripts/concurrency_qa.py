"""Run only against the separate QA Compose stack on localhost:8071."""
import json
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from pathlib import Path
from threading import Barrier
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

BASE = "http://127.0.0.1:8071"
DB = "uth_parking"


class Rpc:
    def __init__(self, login, password):
        self.opener = build_opener(HTTPCookieProcessor(CookieJar()))
        result = self.request("/web/session/authenticate", {"db": DB, "login": login, "password": password})
        assert result.get("result", {}).get("uid"), "Không đăng nhập được tài khoản kiểm thử"

    def request(self, path, params):
        data = json.dumps({"jsonrpc": "2.0", "method": "call", "params": params, "id": 1}).encode()
        req = Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
        with self.opener.open(req, timeout=35) as conn:
            return json.load(conn)

    def raw(self, model, method, args, kwargs=None):
        return self.request("/web/dataset/call_kw/" + model + "/" + method,
                            {"model": model, "method": method, "args": args, "kwargs": kwargs or {}})

    def call(self, model, method, args, **kwargs):
        reply = self.raw(model, method, args, kwargs)
        assert "error" not in reply, reply.get("error", {}).get("data", {}).get("message")
        return reply["result"]


def race(actions, fail_text):
    gate = Barrier(2)

    def run(action):
        gate.wait(timeout=10)
        return action()

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(run, actions))
    assert sum("result" in row for row in rows) == 1
    failure = next(row["error"]["data"]["message"] for row in rows if "error" in row)
    assert any(part in failure for part in fail_text), failure


def main():
    env = dict(line.split("=", 1) for line in Path(".env").read_text().splitlines() if "=" in line and not line.startswith("#"))
    password = env["PARKING_DEMO_PASSWORD"]
    manager = Rpc("parking.manager", password)
    operators = [Rpc("parking.staff", password), Rpc("parking.staff", password)]
    rand = int(uuid4().hex[:8], 16) % 90000
    code = "QA-" + uuid4().hex[:8]
    zone = manager.call("parking.zone", "create", [{"code": code, "name": code, "capacity": 1}])
    plates = [f"88X1{rand + i:05d}" for i in (1, 2)]
    wizards = [rpc.call("parking.gate.in", "create", [{"plate": plate, "zone_id": zone}])
               for rpc, plate in zip(operators, plates)]
    race([lambda rpc=rpc, wid=wid: rpc.raw("parking.gate.in", "action_confirm", [[wid]])
          for rpc, wid in zip(operators, wizards)], ["đã đầy"])
    domain = [["zone_id", "=", zone]]
    tickets = manager.call("parking.ticket", "search_read", [domain], fields=["name", "state", "plate"])
    assert len(tickets) == 1 and tickets[0]["state"] == "parked", tickets

    wizards = []
    for rpc, query in zip(operators, [tickets[0]["plate"], tickets[0]["name"]]):
        wid = rpc.call("parking.gate.out", "create", [{"query": query}])
        rpc.call("parking.gate.out", "action_find", [[wid]])
        rpc.call("parking.gate.out", "write", [[wid], {"method": "cash", "received": True}])
        wizards.append(wid)
    race([lambda rpc=rpc, wid=wid: rpc.raw("parking.gate.out", "action_confirm", [[wid]])
          for rpc, wid in zip(operators, wizards)], ["Không tìm thấy", "đã hoàn tất"])
    rows = manager.call("parking.payment", "search_read", [[["ticket_id", "=", tickets[0]["id"]]]], fields=["amount"])
    assert len(rows) == 1 and rows[0]["amount"] == 5000, rows
    assert manager.call("parking.zone", "read", [[zone]], fields=["free_count"])[0]["free_count"] == 1

    other_zone = manager.call("parking.zone", "create", [{"code": code + "-B", "name": code + "-B", "capacity": 1}])
    same_plate = tickets[0]["plate"]
    wizards = [rpc.call("parking.gate.in", "create", [{"plate": same_plate, "zone_id": area}])
               for rpc, area in zip(operators, (zone, other_zone))]
    race([lambda rpc=rpc, wid=wid: rpc.raw("parking.gate.in", "action_confirm", [[wid]])
          for rpc, wid in zip(operators, wizards)], ["đã có vé"])
    assert manager.call("parking.ticket", "search_count", [[["plate", "=", same_plate], ["state", "=", "parked"]]]) == 1
    print("PASS: tranh chỗ cuối, trả cùng vé và nhận cùng xe tại hai khu vực.")


if __name__ == "__main__":
    main()
