from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestParking(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.staff = cls.env["res.users"].create({
            "name": "Test Staff", "login": "uth-test-staff",
            "group_ids": [Command.set([cls.env.ref("uth_parking.group_parking_staff").id])],
        })
        cls.manager = cls.env["res.users"].create({
            "name": "Test Manager", "login": "uth-test-manager",
            "group_ids": [Command.set([cls.env.ref("uth_parking.group_parking_admin").id])],
        })
        cls.tickets = cls.env["parking.ticket"].with_user(cls.staff)
        cls.zone = cls.env["parking.zone"].create({"name": "Test", "code": "TEST", "capacity": 2})

    def park(self, plate="59-A1 123.45"):
        return self.tickets._check_in(plate, self.zone.id, True)

    def checkout(self, ticket, method):
        ticket.with_user(self.staff)._check_out(method)

    def test_student_and_vehicle_unique(self):
        p = self.env["res.partner"].create({"name": "Sinh viên thử"})
        model = self.env["parking.student"].with_user(self.manager)
        student = model.create({"partner_id": p.id, "code": " 2026001 "})
        self.assertEqual(student.code, "2026001")
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            model.create({"partner_id": p.id, "code": "2026001"})
        vehicles = self.env["parking.vehicle"].with_user(self.manager)
        self.assertEqual(vehicles.create({"plate": "59-a1 123.45"}).plate, "59A112345")
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            vehicles.create({"plate": "59A112345"})

    def test_check_in_and_availability(self):
        ticket = self.park()
        self.assertEqual(ticket.fee, 5000)
        self.assertEqual(ticket.entry_by, self.staff)
        self.assertRegex(ticket.name, r"UTH-\d+")
        self.assertEqual(self.zone.free_count, 1)
        with self.assertRaisesRegex(UserError, "đã có vé"):
            self.park("59A112345")
        self.park("59A112346")
        with self.assertRaisesRegex(UserError, "đã đầy"):
            self.park("59A112347")
        with self.assertRaises(ValidationError):
            self.zone.with_user(self.manager).capacity = 1
        with self.assertRaises(ValidationError):
            self.zone.with_user(self.manager).active = False
        self.zone.with_user(self.manager).capacity = 3
        self.assertEqual(self.zone.free_count, 1)

    def test_inactive_and_unknown_vehicle(self):
        self.zone.active = False
        with self.assertRaisesRegex(UserError, "ngừng hoạt động"):
            self.park()
        self.zone.active = True
        with self.assertRaisesRegex(UserError, "Chưa có biển"):
            self.tickets._check_in("59A112345", self.zone.id, False)

    def test_checkout_by_plate_cash_and_by_ticket_transfer(self):
        for id_, method in enumerate(("cash", "transfer"), 1):
            ticket = self.park(f"59A2{id_:05}")
            query = ticket.plate if method == "cash" else ticket.name
            wizard = self.env["parking.gate.out"].with_user(self.staff).create({"query": query})
            wizard.action_find()
            with self.assertRaisesRegex(UserError, "nhận đủ"):
                wizard.action_confirm()
            wizard.write({"method": method, "received": True})
            wizard.action_confirm()
            self.assertEqual(ticket.state, "done")
            self.assertEqual(ticket.payment_ids.amount, 5000)
            self.assertEqual(ticket.payment_ids.method, method)
            self.assertEqual(ticket.exit_by, self.staff)
            self.assertEqual(len(ticket.payment_ids), 1)
            with self.assertRaisesRegex(UserError, "Không tìm thấy"):
                wizard.action_confirm()
            with self.assertRaises(UserError):
                self.checkout(ticket, method)
            vals = ticket.payment_ids.copy_data()[0]
            vals["name"] += "-duplicate"
            with self.assertRaises(IntegrityError), self.env.cr.savepoint():
                self.env["parking.payment"].create(vals)
        self.assertEqual(self.zone.free_count, 2)

    def test_permissions_and_cancellation(self):
        ticket = self.park()
        for operation in (
            lambda: self.env.ref("uth_parking.fee").with_user(self.staff).write({"fee": 9000}),
            lambda: self.zone.with_user(self.staff).write({"capacity": 9}),
            lambda: ticket.with_user(self.staff).write({"state": "cancelled"}),
            lambda: ticket.with_user(self.staff)._cancel("Test"),
            lambda: self.env["parking.payment"].with_user(self.staff).search([]),
        ):
            with self.assertRaises(AccessError):
                operation()
        with self.assertRaises(ValidationError):
            ticket.with_user(self.manager)._cancel(" ")
        ticket.with_user(self.manager)._cancel("Biển số nhập nhầm")
        self.assertEqual(ticket.state, "cancelled")
        self.assertEqual(ticket.cancelled_by, self.manager)
        self.assertFalse(ticket.payment_ids)
        paid = self.park()
        self.checkout(paid, "cash")
        with self.assertRaises(AccessError):
            paid.payment_ids.with_user(self.manager).unlink()
        with self.assertRaises(AccessError):
            paid.with_user(self.manager).unlink()
        with self.assertRaises(UserError):
            paid.with_user(self.manager)._cancel("Test")

    def test_fee_snapshot_and_dashboard(self):
        admin = self.tickets.with_user(self.manager)
        previous = admin.dashboard_data()
        ticket = self.park()
        self.env.ref("uth_parking.fee").with_user(self.manager).fee = 7000
        next_ticket = self.park("59A112346")
        self.assertEqual(ticket.fee, 5000)
        self.assertEqual(next_ticket.fee, 7000)
        self.checkout(ticket, "cash")
        report = admin.dashboard_data(7)
        self.assertEqual(report["today_in"] - previous["today_in"], 2)
        self.assertEqual(report["today_out"] - previous["today_out"], 1)
        self.assertEqual(report["revenue_today"] - previous["revenue_today"], 5000)
        self.assertEqual(report["revenue_month"] - previous["revenue_month"], 5000)
        self.assertEqual(report["occupied"] - previous["occupied"], 1)
        staff = self.tickets.dashboard_data()
        self.assertNotIn("revenue_today", staff)
        self.assertFalse(staff["finance"])
        with self.assertRaises(ValidationError):
            admin.dashboard_data(-1)

    def test_archive_vehicle_and_manage_operator(self):
        ticket = self.park()
        vehicle = ticket.vehicle_id.with_user(self.manager)
        with self.assertRaises(ValidationError):
            vehicle.active = False
        with self.assertRaises(ValidationError):
            vehicle.plate = "59A112346"
        self.checkout(ticket, "cash")
        vehicle.active = False
        with self.assertRaisesRegex(UserError, "Xe đã lưu trữ"):
            self.park()
        vehicle.active = True
        self.assertEqual(self.park().vehicle_id, vehicle)

        ops = self.env["parking.operator"].with_user(self.manager)
        with self.assertRaises(AccessError):
            ops.with_user(self.staff).create({"name": "Trực ca"})
        operator = ops.create({"name": "Trực ca"})
        self.assertEqual(operator.name, "Trực ca")
        operator.name = "Ca sáng"
        self.assertEqual(operator.sudo().employee_id.name, "Ca sáng")
        operator.active = False
        self.assertFalse(operator.active)
