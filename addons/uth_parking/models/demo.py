from datetime import timedelta
from random import Random

from odoo import Command, api, fields, models

from .parking import PARKING_FEE


class ParkingDemo(models.Model):
    _inherit = "parking.ticket"

    @api.model
    def _seed_demo(self, password):
        params = self.env["ir.config_parameter"].sudo()
        if params.get_param("uth_parking.demo_seeded"):
            return
        rand = Random(1945)
        since = fields.Datetime.now()
        vehicles = self.env["parking.vehicle"].create([
            {"plate": f"59D1{i:05}", "brand": ["Honda", "Yamaha", "Suzuki"][i % 3],
             "color": ["Đen", "Trắng", "Xanh"][i % 3]}
            for i in range(1, 121)
        ])
        users = self.env["res.users"].create([
            {"name": name, "login": login, "password": password, "lang": "vi_VN", "tz": "Asia/Ho_Chi_Minh",
             "group_ids": [Command.set([self.env.ref(group).id])]}
            for name, login, group in [
                ("Quản lý Demo", "parking.manager", "uth_parking.group_parking_admin"),
                ("Bảo vệ Demo", "parking.staff", "uth_parking.group_parking_staff"),
            ]
        ])
        employees = self.env["hr.employee"].create([{"name": f"Nhân viên Demo {i}"} for i in range(1, 6)])
        self.env["parking.operator"].create([
            {"employee_id": emp.id, "user_id": users[i].id if i < 2 else False}
            for i, emp in enumerate(employees)
        ])
        zones = [self.env.ref("uth_parking.zone_" + label) for label in "abc"]
        # Stable distribution. Offsets end before the next ticket for the same motorbike.
        for i in range(488):
            entry = since - timedelta(hours=694 - i * 1.4)
            vehicle = vehicles[i % 120]
            zone = rand.choice(zones)
            actor = users[i % 2]
            ticket = self._new_ticket(vehicle, zone, actor.id, entry, PARKING_FEE, "Dữ liệu trình diễn", source="demo")
            ticket._finish("cash" if i % 3 else "transfer", actor.id, entry + timedelta(minutes=rand.randint(20, 90)))
        for i in range(12):
            self._new_ticket(
                vehicles[i], zones[i % 3], users[1].id, since - timedelta(minutes=5 + i * 4),
                PARKING_FEE, "Dữ liệu trình diễn", source="demo",
            )
        params.set_param("uth_parking.demo_seeded", "1")
