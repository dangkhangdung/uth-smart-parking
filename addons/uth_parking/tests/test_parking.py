from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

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
        cls.outsider = cls.env["res.users"].create({
            "name": "Test Internal User", "login": "uth-test-internal",
            "group_ids": [Command.set([cls.env.ref("base.group_user").id])],
        })
        cls.tickets = cls.env["parking.ticket"].with_user(cls.staff)
        cls.zone = cls.env["parking.zone"].create({"name": "Test", "code": "TEST", "capacity": 2})

    def park(self, plate="59-A1 123.45"):
        return self.tickets._check_in(plate, self.zone.id, True)

    def checkout(self, ticket, method):
        ticket.with_user(self.staff)._check_out(method)

    def test_guard_can_start_webclient_with_existing_odoobot_chat(self):
        user = self.staff.with_user(self.staff)
        bot = self.env.ref("base.partner_root")
        chat = self.env["discuss.channel"].with_context(install_mode=True).create({
            "name": "Existing OdooBot chat",
            "channel_type": "chat",
            "channel_member_ids": [
                Command.create({"partner_id": partner.id}) for partner in bot | self.staff.partner_id
            ],
        })
        user.sudo().odoobot_state = "not_initialized"

        user._on_webclient_bootstrap()

        self.assertEqual(user.odoobot_state, "not_initialized")
        with self.assertRaises(AccessError):
            chat.with_user(self.staff).read(["name"])

    def test_vehicle_plate_unique(self):
        vehicles = self.env["parking.vehicle"].with_user(self.manager)
        vehicle = vehicles.create({"plate": "59-a1 123.45"})
        self.assertEqual(vehicle.plate, "59A112345")
        self.assertEqual(vehicles.search([("plate", "ilike", "a1 123.45")]), vehicle)
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            vehicles.create({"plate": "59A112345"})

    def test_check_in_does_not_copy_legacy_student(self):
        contact = self.env["res.partner"].create({"name": "Liên hệ cũ"})
        legacy = self.env["parking.student"].create({"partner_id": contact.id, "code": "OLD001"})
        vehicle = self.env["parking.vehicle"].create({"plate": "59-A1 123.45", "student_id": legacy.id})
        ticket = self.park()
        self.assertEqual(ticket.vehicle_id, vehicle)
        self.assertFalse(ticket.sudo().student_id)
        self.assertEqual(vehicle.student_id, legacy)
        self.checkout(ticket, "cash")
        self.assertEqual(ticket.sudo().payment_ids.amount, 5000)
        for user in (self.staff, self.manager):
            with self.assertRaises(AccessError):
                self.env["parking.student"].with_user(user).search([])
            self.assertNotIn("student_id", vehicle.with_user(user).fields_get())
            self.assertNotIn("student_id", ticket.with_user(user).fields_get())

    def test_check_in_and_availability(self):
        ticket = self.park()
        self.assertEqual(ticket.fee, 5000)
        self.assertEqual(ticket.entry_by, self.staff)
        self.assertRegex(ticket.name, r"UTH-\d+")
        self.assertEqual(self.zone.free_count, 1)
        with self.assertRaisesRegex(UserError, "đã có vé"):
            self.park("59A112345")
        next_ticket = self.park("59A112346")
        self.assertNotEqual(next_ticket.name, ticket.name)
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

    def test_gate_in_saves_brand_only_for_new_vehicles(self):
        model = self.env["parking.gate.in"].with_user(self.staff)
        vehicles = self.env["parking.vehicle"]
        wizard = model.create({"plate": "59-X1 123.45", "zone_id": self.zone.id, "brand": "Yamaha"})
        wizard.action_confirm()
        vehicle = vehicles.search([("plate", "=", "59X112345")])
        self.assertEqual(vehicle.brand, "Yamaha")
        self.checkout(vehicle.ticket_ids, "cash")

        returning = model.create({"plate": "59X112345", "zone_id": self.zone.id, "brand": "Honda"})
        self.assertEqual(returning.existing_brand, "Yamaha")
        returning.action_confirm()
        self.assertEqual(vehicle.brand, "Yamaha")

        custom = model.create({"plate": "59X112346", "zone_id": self.zone.id, "brand": "other"})
        with self.assertRaisesRegex(ValidationError, "Nhập tên hãng"):
            custom.action_confirm()
        custom.other_brand = "  Benelli  "
        custom.action_confirm()
        self.assertEqual(vehicles.search([("plate", "=", "59X112346")]).brand, "Benelli")

    def test_gate_in_model_choice_saves_brand_and_model_separately(self):
        gate = self.env["parking.gate.in"].with_user(self.staff)
        plate = "59X112347"
        first = gate.create({"plate": plate, "zone_id": self.zone.id, "brand": "model:Honda:Vario"})
        first.action_confirm()
        vehicle = self.env["parking.vehicle"].search([("plate", "=", plate)])
        self.assertEqual((vehicle.brand, vehicle.model_name), ("Honda", "Vario"))
        self.checkout(vehicle.ticket_ids, "cash")

        returning = gate.create({"plate": plate, "zone_id": self.zone.id, "brand": "model:Yamaha:Janus"})
        self.assertEqual((returning.existing_brand, returning.existing_model), ("Honda", "Vario"))
        returning.action_confirm()
        self.assertEqual((vehicle.brand, vehicle.model_name), ("Honda", "Vario"))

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
            self.assertGreaterEqual(ticket.exit_at, ticket.entry_at)
            self.assertEqual(ticket.exit_at, ticket.payment_ids.paid_at)
            self.assertEqual(ticket.payment_ids.search([("plate", "ilike", f"59-A2 {id_:05}")]), ticket.payment_ids)
            self.assertEqual(len(ticket.payment_ids), 1)
            self.assertIn(ticket.name, wizard.action_confirm()["params"]["message"])
            self.assertEqual(len(ticket.payment_ids), 1)
            with self.assertRaises(UserError):
                self.checkout(ticket, method)
            vals = ticket.payment_ids.copy_data()[0]
            vals["name"] += "-duplicate"
            with self.assertRaises(IntegrityError), self.env.cr.savepoint():
                self.env["parking.payment"].create(vals)
        self.assertEqual(self.zone.free_count, 2)

    def test_replayed_check_in_after_checkout_does_not_start_new_visit(self):
        gate_in = self.env["parking.gate.in"].with_user(self.staff)
        wizard = gate_in.create({"plate": "59A112345", "zone_id": self.zone.id})
        first = wizard.action_confirm()
        ticket = self.tickets._find_parked(wizard.plate)
        self.checkout(ticket, "cash")

        replay = wizard.action_confirm()["params"]
        self.assertEqual(first["params"]["type"], "success")
        self.assertEqual(replay["type"], "warning")
        self.assertIn(ticket.name, replay["message"])
        self.assertIn("đã trả xe", replay["message"])
        self.assertIn("mở lượt nhận xe mới", replay["message"])
        self.assertEqual(self.tickets.search_count([("plate", "=", wizard.plate)]), 1)
        with self.assertRaisesRegex(UserError, ticket.name):
            self.tickets._find_parked(ticket.name)
        with self.assertRaises(AccessError):
            wizard.write({"confirmed_ticket_id": False})

        new_visit = wizard.sudo().copy().with_user(self.staff)
        new_visit.action_confirm()
        self.assertNotEqual(self.tickets._find_parked(wizard.plate).name, ticket.name)

    def test_permissions_and_cancellation(self):
        ticket = self.park()
        for operation in (
            lambda: self.env.ref("uth_parking.fee").with_user(self.staff).write({"fee": 9000}),
            lambda: ticket.with_user(self.staff).write({"state": "cancelled"}),
        ):
            with self.assertRaises(AccessError):
                operation()
        with self.assertRaises(ValidationError):
            ticket.with_user(self.manager)._cancel(" ")
        self.zone.with_user(self.staff).write({"capacity": 9})
        ticket.with_user(self.staff)._cancel("Biển số nhập nhầm")
        self.assertEqual(ticket.state, "cancelled")
        self.assertEqual(ticket.cancelled_by, self.staff)
        self.assertFalse(ticket.payment_ids)
        ticket.sudo().write({"entry_at": ticket.cancelled_at - timedelta(minutes=8)})
        with patch.object(fields.Datetime, "now", return_value=ticket.cancelled_at + timedelta(hours=2)):
            self.assertEqual(ticket.stay_minutes, 8)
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
        with self.assertRaises(AccessError):
            self.env.ref("uth_parking.fee").with_user(self.manager).fee = 7000
        next_ticket = self.park("59A112346")
        self.assertEqual(ticket.fee, 5000)
        self.assertEqual(next_ticket.fee, 5000)
        self.checkout(ticket, "cash")
        report = admin.dashboard_data(7)
        self.assertEqual(report["today_in"] - previous["today_in"], 2)
        self.assertEqual(report["today_out"] - previous["today_out"], 1)
        self.assertEqual(report["revenue_today"] - previous["revenue_today"], 5000)
        self.assertEqual(report["revenue_month"] - previous["revenue_month"], 5000)
        self.assertEqual(report["occupied"] - previous["occupied"], 1)
        self.assertEqual(report["recent_payments"][0]["amount"], 5000)
        staff = self.tickets.dashboard_data()
        self.assertEqual(staff["revenue_today"], report["revenue_today"])
        self.assertEqual(staff["recent_payments"][0]["amount"], 5000)
        self.assertTrue(staff["finance"])
        with self.assertRaises(ValidationError):
            admin.dashboard_data(-1)

    def test_invalid_plate_and_missing_ticket(self):
        for plate in ("", "   ", "ABC", "59-A1 12!45"):
            with self.assertRaises(ValidationError):
                self.park(plate)
        wizard = self.env["parking.gate.out"].with_user(self.staff).create({"query": "UTH-999999999"})
        with self.assertRaisesRegex(UserError, "Không tìm thấy"):
            wizard.action_find()
        ticket = self.park()
        with self.assertRaises(ValidationError):
            self.checkout(ticket, "unsupported")
        self.assertEqual(ticket.state, "parked")
        self.assertFalse(ticket.payment_ids)

    def test_empty_database_dashboard(self):
        report = self.tickets.with_user(self.manager).dashboard_data()
        self.assertEqual((report["today_in"], report["today_out"], report["occupied"]), (0, 0, 0))
        self.assertEqual((report["revenue_today"], report["revenue_month"]), (0, 0))
        self.assertFalse(report["recent"])
        self.assertFalse(report["recent_payments"])
        self.assertEqual(report["free"], report["capacity"])

    def test_revenue_report_periods_and_details(self):
        payment = self.env["parking.payment"].with_user(self.manager)
        with self.assertRaises(AccessError):
            payment.with_user(self.outsider).revenue_summary()
        with self.assertRaises(AccessError):
            payment.with_user(self.outsider).open_revenue_details("all")
        with self.assertRaises(ValidationError):
            payment.revenue_summary("invalid")

        model = self.env["parking.ticket"]
        for index, (paid_at, method) in enumerate([
            (datetime(2025, 11, 30, 16, 59), "cash"),
            (datetime(2025, 12, 1, 16, 59), "transfer"),
            (datetime(2025, 12, 1, 17, 0), "cash"),
        ], 1):
            vehicle = self.env["parking.vehicle"].create({"plate": f"60A2{index:05}"})
            ticket = model._new_ticket(vehicle, self.zone, self.staff.id, paid_at - timedelta(minutes=2), 5000)
            ticket._finish(method, self.staff.id, paid_at)

        now = datetime(2025, 12, 2, 12, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
        with patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            report = payment.with_context(tz="UTC").revenue_summary("month")
            self.assertEqual(report["totals"], {"cash": 5000, "transfer": 5000, "total": 10000, "count": 2})
            self.assertEqual([row["label"] for row in report["rows"]], ["02/12/2025", "01/12/2025"])
            self.assertEqual(payment.revenue_summary("today")["totals"]["total"], 5000)
            self.assertEqual(payment.revenue_summary("previous_month")["totals"]["total"], 5000)
            self.assertEqual(payment.revenue_summary("week")["totals"]["total"], 15000)
            all_time = payment.revenue_summary("all")
            self.assertEqual(all_time["interval"], "month")
            self.assertEqual([row["label"] for row in all_time["rows"]], ["12/2025", "11/2025"])
            for advanced in (False, True):
                details = payment.open_revenue_details("today", advanced)
                self.assertEqual(payment.search_count(details["domain"]), 1)
                self.assertEqual(details["views"][0][1], "pivot" if advanced else "list")

    def test_visit_report_counts_by_local_entry_date(self):
        model = self.env["parking.ticket"]
        visits = model.with_user(self.manager).with_context(tz="UTC")
        with self.assertRaises(AccessError):
            model.with_user(self.outsider).visits_summary()
        with self.assertRaises(AccessError):
            model.with_user(self.outsider).open_visits_details("all", True)
        with self.assertRaises(ValidationError):
            visits.open_visits_details("invalid")

        def visit(plate, entry):
            vehicle = self.env["parking.vehicle"].create({"plate": plate})
            return model._new_ticket(vehicle, self.zone, self.staff.id, entry, 5000)

        overnight = visit("60A210001", datetime(2025, 11, 30, 16, 59))
        overnight._finish("cash", self.staff.id, datetime(2025, 11, 30, 17, 1))
        cancelled = visit("60A210002", datetime(2025, 11, 30, 17))
        cancelled.with_user(self.manager)._cancel("Kiểm thử")
        parked = visit("60A210003", datetime(2025, 12, 1, 17))
        same_day = visit("60A210004", datetime(2025, 12, 1, 18))
        same_day._finish("transfer", self.staff.id, datetime(2025, 12, 1, 18, 1))

        now = datetime(2025, 12, 2, 12, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
        with patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            month = visits.visits_summary()
            self.assertEqual(month["totals"], {"total": 3, "parked": 1, "done": 1, "cancelled": 1})
            self.assertEqual([row["label"] for row in month["rows"]], ["02/12/2025", "01/12/2025"])
            self.assertEqual(month["rows"][1]["cancelled"], 1)
            self.assertEqual(visits.visits_summary("today")["totals"]["total"], 2)
            self.assertEqual(visits.visits_summary("previous_month")["totals"]["done"], 1)
            self.assertEqual(visits.visits_summary("week")["totals"]["total"], 4)
            all_time = visits.visits_summary("all")
            self.assertEqual(all_time["interval"], "month")
            self.assertEqual([row["label"] for row in all_time["rows"]], ["12/2025", "11/2025"])
            for advanced in (False, True):
                details = visits.open_visits_details("today", advanced)
                self.assertEqual(set(visits.search(details["domain"]).ids), {parked.id, same_day.id})
                self.assertEqual(details["views"][0][1], "pivot" if advanced else "list")

    def test_account_management_and_audit(self):
        accounts = self.env["parking.account"].with_user(self.manager)
        credentials = accounts.create_guard("Bảo vệ thử", " Uth-QA-Guard ")
        user = self.env["res.users"].browse(credentials["id"])
        group = self.env.ref("uth_parking.group_parking_staff")
        self.assertEqual(user.group_ids, group)
        self.assertEqual(user.login, "uth-qa-guard")
        profile = self.env["parking.operator"].with_user(self.manager).search([("user_id", "=", user.id)])
        self.assertEqual(profile.login, user.login)
        self.assertEqual(profile.account_status, "active")
        self.env.cr.execute("SELECT password FROM res_users WHERE id=%s", [user.id])
        hashed = self.env.cr.fetchone()[0]
        self.assertNotEqual(hashed, credentials["password"])
        self.assertTrue(user._crypt_context().verify(credentials["password"], hashed))
        accounts.update_guard(user.id, "Bảo vệ cập nhật", "uth-qa-guard")
        self.assertEqual(profile.name, "Bảo vệ cập nhật")
        first_token = user._compute_session_token("test-session")
        accounts.set_guard_active(user.id, False)
        self.assertFalse(user.active)
        self.assertEqual(profile.account_status, "locked")
        self.assertTrue(profile.active)
        locked = accounts.accounts(query="uth-qa-guard", role="staff", status="locked")
        self.assertEqual([account["id"] for account in locked["rows"]], [user.id])
        accounts.set_guard_active(user.id, True)
        self.assertTrue(user.active)
        self.assertEqual(profile.account_status, "active")
        self.assertNotEqual(user._compute_session_token("test-session"), first_token)
        reset = accounts.reset_guard_password(user.id)
        self.assertNotEqual(reset["password"], credentials["password"])
        audit = self.env["parking.account.event"].with_user(self.manager).search([("target_login", "=", user.login)])
        self.assertEqual(audit.mapped("operation"), ["reset", "unlock", "lock", "edit", "create"])
        self.assertEqual(audit.actor_id, self.manager)
        self.assertNotIn(reset["password"], "".join(filter(None, audit.mapped("detail"))))
        with self.assertRaises(AccessError):
            audit.unlink()

    def test_guard_cannot_manage_accounts_or_change_groups(self):
        accounts = self.env["parking.account"].with_user(self.staff)
        for operation in (
            accounts.accounts,
            lambda: accounts.create_guard("Bảo vệ thử", "uth-qa-no-create"),
            lambda: accounts.update_guard(self.manager.id, "Thử", "uth-qa-no-edit"),
            lambda: accounts.reset_guard_password(self.manager.id),
            lambda: accounts.set_guard_active(self.manager.id, False),
            lambda: self.env["parking.account.event"].with_user(self.staff).search([]),
            lambda: self.staff.with_user(self.staff).write({"group_ids": [Command.link(self.env.ref("uth_parking.group_parking_admin").id)]}),
        ):
            with self.assertRaises(AccessError):
                operation()
        with self.assertRaises(AccessError):
            accounts.with_user(self.manager).reset_guard_password(self.env.ref("base.user_admin").id)

    def test_guard_workspace_limits_odoo_menus_and_directory(self):
        menus = self.env["ir.ui.menu"].with_user(self.staff).load_menus(False)
        self.assertEqual(
            [menus[menu_id]["xmlid"] for menu_id in menus["root"]["children"]],
            ["uth_parking.parking_root"],
        )
        self.assertNotIn("uth_parking.menu_accounts", {item.get("xmlid") for item in menus.values()})
        contact = self.env["res.partner"].create({"name": "Liên hệ ngoài bãi xe"})
        directory = self.env["res.partner"].with_user(self.staff)
        self.assertFalse(directory.search([("id", "=", contact.id)]))
        self.assertTrue(directory.search([("id", "=", self.staff.partner_id.id)]))
        with self.assertRaises(AccessError), self.env.cr.savepoint():
            directory.create({"name": "Liên hệ mới"})

    def test_local_day_month_and_recent_transactions(self):
        zone = ZoneInfo("Asia/Ho_Chi_Minh")
        now = datetime(2026, 1, 1, 12, tzinfo=zone)
        model = self.env["parking.ticket"]
        for index, (entry, paid_at) in enumerate([
            (datetime(2025, 12, 31, 16, 55), datetime(2025, 12, 31, 16, 59)),
            (datetime(2025, 12, 31, 17, 0), datetime(2025, 12, 31, 17, 2)),
        ], 1):
            vehicle = self.env["parking.vehicle"].create({"plate": f"60A1{index:05}"})
            ticket = model._new_ticket(vehicle, self.zone, self.staff.id, entry, 5000)
            ticket._finish("cash", self.staff.id, paid_at)
        with patch("odoo.addons.uth_parking.models.dashboard.datetime", wraps=datetime) as clock:
            clock.now.return_value = now
            report = model.with_user(self.manager).with_context(tz="UTC").dashboard_data(7)
        self.assertEqual((report["today_in"], report["today_out"]), (1, 1))
        self.assertEqual((report["revenue_today"], report["revenue_month"]), (5000, 5000))
        self.assertEqual(report["daily"][-2]["revenue"], 5000)
        self.assertEqual(report["monthly"][-2], {"label": "12/2025", "revenue": 5000})
        self.assertEqual(report["monthly"][-1], {"label": "01/2026", "revenue": 5000})
        self.assertEqual([row["plate"] for row in report["recent_payments"]], ["60A100002", "60A100001"])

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

    def test_electric_plate_normalization_and_lookup(self):
        ticket = self.park("59-MĐ1 123.45")
        self.assertEqual(ticket.plate, "59MD112345")
        self.assertEqual(self.tickets._find_parked("59-md1 123.45"), ticket)
        self.assertEqual(self.tickets._find_parked("59-MĐ1 123.45"), ticket)
        self.assertEqual(self.tickets.search([("plate", "ilike", "Mđ1 123")]), ticket)
        with self.assertRaises(UserError), self.env.cr.savepoint():
            self.park("59-MD1 123.45")
        self.checkout(ticket, "cash")
        self.assertEqual(self.park("59-md1 123.45").vehicle_id, ticket.vehicle_id)
        for invalid in ("59-MĐ0 123.45", "59-MĐ12 123.45"):
            with self.subTest(plate=invalid), self.assertRaises(ValidationError), self.env.cr.savepoint():
                self.park(invalid)

    def test_archived_vehicle_is_recognized_by_gate_in(self):
        vehicle = self.env["parking.vehicle"].create({"plate": "59-MĐ1 543.21", "brand": "Yadea"})
        vehicle.active = False
        wizard = self.env["parking.gate.in"].with_user(self.staff).create({
            "plate": "59-MD1 543.21", "zone_id": self.zone.id, "allow_create": True,
        })
        self.assertEqual(wizard.vehicle_id, vehicle)
        self.assertFalse(wizard.existing_vehicle_active)
        with self.assertRaisesRegex(UserError, "Xe đã lưu trữ"), self.env.cr.savepoint():
            wizard.action_confirm()

    def test_operator_links_only_parking_users_in_company(self):
        ops = self.env["parking.operator"].with_user(self.manager)
        admin = self.env.ref("base.user_admin")
        allowed = self.env["res.users"].search(ops._parking_user_domain())
        self.assertIn(self.staff, allowed)
        self.assertIn(self.manager, allowed)
        self.assertNotIn(admin, allowed)
        self.assertNotIn(self.outsider, allowed)
        company = self.env["res.company"].create({"name": "Công ty kiểm thử khác"})
        foreign_guard = self.staff.copy({
            "login": "uth-test-other-company",
            "company_id": company.id,
            "company_ids": [Command.set(company.ids)],
        })
        operator = ops.create({"name": "Trực ca", "user_id": self.staff.id})
        for user in (admin, self.outsider, foreign_guard):
            with self.subTest(login=user.login):
                with self.assertRaises(ValidationError), self.env.cr.savepoint():
                    ops.create({"name": "Hồ sơ thử", "user_id": user.id})
                with self.assertRaises(ValidationError), self.env.cr.savepoint():
                    operator.user_id = user
                self.assertEqual(operator.sudo().user_id, self.staff)
        with self.assertRaises(ValidationError), self.env.cr.savepoint():
            ops.with_context(default_user_id=admin.id).create({"name": "Hồ sơ thử"})
        operator.user_id = False
        self.assertFalse(operator.user_id)

    def test_cancelled_ticket_receipt_displays_no_collection(self):
        ticket = self.park()
        report = self.env["ir.actions.report"].with_user(self.staff)
        parked_html, _ = report._render_qweb_html("uth_parking.action_ticket_print", ticket.ids)
        self.assertIn("Phí gửi xe", parked_html.decode())
        ticket._cancel("Biển số nhập nhầm")
        cancelled_html, _ = report._render_qweb_html("uth_parking.action_ticket_print", ticket.ids)
        html = cancelled_html.decode()
        self.assertIn("Số tiền đã thu:", html)
        self.assertIn("0 VNĐ", html)
        self.assertNotIn("Phí gửi xe", html)
        self.assertNotIn("Phương thức", html)
        self.assertFalse(ticket.payment_ids)


    def test_plate_search_all_operators(self):
        first = self.park("59-A1 123.45")
        other = self.park("59-MĐ1 123.46")
        self.checkout(first, "cash")
        self.checkout(other, "transfer")
        for left, right in (
            (first.vehicle_id, other.vehicle_id),
            (first, other),
            (first.payment_ids, other.payment_ids),
        ):
            model = left.with_user(self.staff)
            only_examples = [("id", "in", [left.id, right.id])]
            variants = ("59A112345", "59-A1 123.45", "59a112345", " 59-a1 123.45 ")
            for value in variants:
                for operator, expected in (("=", left.id), ("!=", right.id)):
                    with self.subTest(model=model._name, operator=operator, value=value):
                        self.assertEqual(model.search(only_examples + [("plate", operator, value)]).ids, [expected])
            checks = [
                ("in", ["59-a1 123.45", False, "", "00-not-a-plate"], [left.id]),
                ("not in", ["59-A1 123.45", False, ""], [right.id]),
                ("in", [], []),
                ("not in", [], [left.id, right.id]),
                ("=", " 59-md1 123.46 ", [right.id]),
                ("=", "59-mđ1 123.46", [right.id]),
                ("=", False, []), ("=", "", []),
                ("like", "a1 123.", [left.id]), ("not like", "a1 123.", [right.id]),
                ("ilike", "mđ1 123.", [right.id]), ("not ilike", "mđ1 123.", [left.id]),
                ("=like", "59-a_ 123.%", [left.id]), ("=ilike", "59-mđ1 123._6", [right.id]),
            ]
            for operator, value, ids in checks:
                with self.subTest(model=model._name, operator=operator, value=value):
                    self.assertEqual(set(model.search(only_examples + [("plate", operator, value)]).ids), set(ids))

    def test_plate_rejects_ambiguous_or_control_characters(self):
        for invalid in ("59A1-----12345", "59A1\n12345", "59A-123.45", "----", "59MĐ11234",
                        "59-A1\u200b123.45", "59-\u00df 12345", "59-A\u017f 12345", "59-A\u0131 12345",
                        "59-A\u212a 12345", " " * 40 + "59A112345"):
            with self.subTest(plate=invalid), self.assertRaisesRegex(ValidationError, "Biển số xe máy"):
                self.park(invalid)
        self.assertEqual(self.park(" 59 - a1 123.45 ").plate, "59A112345")
        self.assertEqual(self.park("59-AA 1234").plate, "59AA1234")

    def test_plate_search_does_not_alias_non_ascii_letters(self):
        vehicle_model = self.env["parking.vehicle"].with_user(self.staff)
        vehicle = vehicle_model.create({"plate": "59-SS 12345"})
        self.assertEqual(vehicle_model.search([("plate", "=", "59-ss 12345")]), vehicle)
        self.assertFalse(vehicle_model.search([("plate", "=", "59-\u00df 12345")]))

    def test_demo_seed_preserves_existing_zone_capacity(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_param("uth_parking.demo_seeded", False)
        zone = self.env.ref("uth_parking.zone_a")
        zone.capacity = zone.parked_count + 4
        existing_ticket = self.tickets._check_in("59-AZ 987.65", zone.id, True)
        zone_base = (zone.capacity, zone.parked_count, zone.active, zone.revision)
        targets = ("parking.ticket", "parking.payment", "parking.vehicle", "res.users", "hr.employee", "parking.operator")
        initial_counts = {model: self.env[model].sudo().with_context(active_test=False).search_count([]) for model in targets}
        with self.assertRaisesRegex(UserError, "4 chỗ trống"), self.env.cr.savepoint():
            self.env["parking.ticket"]._seed_demo("test-demo-only")
        self.assertFalse(params.get_param("uth_parking.demo_seeded"))
        self.assertEqual((zone.capacity, zone.parked_count, zone.active, zone.revision), zone_base)
        self.assertEqual(existing_ticket.state, "parked")
        self.assertEqual(
            {model: self.env[model].sudo().with_context(active_test=False).search_count([]) for model in targets},
            initial_counts,
        )
        params.set_param("uth_parking.demo_seeded", "1")
        self.env["parking.ticket"]._seed_demo("test-demo-only")
        self.assertEqual(self.env["parking.ticket"].sudo().search_count([]), initial_counts["parking.ticket"])

    def test_zone_normalization_and_capacity_limits(self):
        zones = self.env["parking.zone"].with_user(self.staff)
        zone, second = zones.create([
            {"name": " Khu QA ", "code": " qa ", "capacity": "4"},
            {"name": "Khu phụ", "code": "aux", "capacity": 1},
        ])
        self.assertEqual((zone.code, zone.name, zone.capacity), ("QA", "Khu QA", 4))
        self.assertEqual(second.code, "AUX")
        second.code = " new "
        self.assertEqual(second.code, "NEW")
        for values in (
            {"code": "   "}, {"code": "\u200b"}, {"name": "\u200b  "}, {"name": " "},
            {"capacity": 0}, {"capacity": -1}, {"capacity": "1.5"}, {"capacity": 1.5},
            {"capacity": True}, {"capacity": 2_147_483_648}, {"capacity": "99999999999999999999"},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ValidationError):
                    second.write(values)
                with self.assertRaises(ValidationError):
                    zones.create({"code": "INVALID", "name": "Test", "capacity": 1, **values})
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            second.code = " Qa "
        with self.assertRaises(IntegrityError), self.env.cr.savepoint():
            zones.create([
                {"code": " batch ", "name": "A", "capacity": 1},
                {"code": "BATCH", "name": "B", "capacity": 1},
            ])
        self.assertFalse(zones.search([("code", "=", "BATCH")]))
        second.capacity = 2_147_483_647
        self.assertEqual(second.capacity, 2_147_483_647)

    def test_gate_replay_after_cancel_or_input_change(self):
        gate = self.env["parking.gate.in"].with_user(self.staff)
        wizard = gate.create({"plate": "59A112345", "zone_id": self.zone.id})
        wizard.action_confirm()
        ticket = self.tickets._find_parked(wizard.plate)
        replay = wizard.action_confirm()["params"]
        self.assertEqual(replay["type"], "warning")
        self.assertIn("đang gửi", replay["message"])
        other_zone = self.env["parking.zone"].create({"code": "REPLAY", "name": "Khu khác", "capacity": 1})
        wizard.zone_id = other_zone
        with self.assertRaisesRegex(UserError, ticket.name):
            wizard.action_confirm()
        wizard.write({"zone_id": self.zone.id, "plate": "59A112346"})
        with self.assertRaisesRegex(UserError, ticket.name):
            wizard.action_confirm()
        wizard.plate = ticket.plate
        ticket._cancel("Nhập nhầm")
        replay = wizard.action_confirm()["params"]
        self.assertEqual(replay["type"], "warning")
        self.assertIn("đã hủy", replay["message"])
        self.assertFalse(ticket.payment_ids)
        self.assertEqual(self.tickets.search_count([("plate", "=", "59A112345")]), 1)

    def test_gate_out_replay_reports_previous_payment(self):
        ticket = self.park()
        wizard = self.env["parking.gate.out"].with_user(self.staff).create({"query": ticket.name})
        wizard.action_find()
        wizard.write({"method": "transfer", "received": True})
        self.assertEqual(wizard.action_confirm()["params"]["type"], "success")
        replay = wizard.action_confirm()["params"]
        self.assertEqual(replay["type"], "warning")
        self.assertIn("Không thu thêm tiền", replay["message"])
        wizard.query = "59A112346"
        with self.assertRaisesRegex(UserError, ticket.name):
            wizard.action_confirm()
        self.assertEqual(len(ticket.payment_ids), 1)
        self.assertEqual(ticket.payment_ids.amount, 5000)

    def test_failed_operations_rollback_new_vehicle_or_payment(self):
        ticket = self.park()
        self.park("59A112346")
        with self.assertRaisesRegex(UserError, "đã đầy"):
            self.park("59A112347")
        self.assertFalse(self.env["parking.vehicle"].search([("plate", "=", "59A112347")]))
        with self.assertRaises(IntegrityError):
            ticket.sudo()._finish("cash", self.staff.id, ticket.entry_at - timedelta(minutes=1))
        self.assertEqual(ticket.state, "parked")
        self.assertFalse(ticket.payment_ids)
        self.checkout(ticket, "cash")
        self.assertEqual(ticket.payment_ids.amount, 5000)

    def test_account_profile_status_and_initial_roster(self):
        model = self.env["parking.account"].with_user(self.manager)
        guard_id = model.create_guard("Bảo vệ kiểm thử", "baove01")["id"]
        extra_id = model.create_guard("Bảo vệ ngoài danh sách", "uth-extra-guard")["id"]
        profile_model = self.env["parking.operator"].sudo()
        guard = profile_model.search([("user_id", "=", guard_id)])
        extra = profile_model.search([("user_id", "=", extra_id)])
        extra.active = False
        self.assertEqual(guard.account_role, "staff")
        self.assertEqual(model.accounts(query="baove01")["rows"][0]["profile_status"], "active")
        self.assertTrue(model.accounts(query="baove01")["rows"][0]["initial_roster"])
        self.assertEqual(model.accounts(query="uth-extra-guard")["rows"][0]["profile_status"], "archived")
        self.assertFalse(model.accounts(query="uth-extra-guard")["rows"][0]["initial_roster"])
        model.set_guard_active(guard_id, False)
        self.assertEqual(guard.account_status, "locked")
        extra.user_id.write({"group_ids": [Command.set([self.env.ref("base.group_user").id])]})
        self.assertEqual(extra.account_status, "ineligible")
        self.assertFalse(model.accounts(query="uth-extra-guard")["rows"])
        self.assertEqual(profile_model.sudo()._ensure_guard_profile(guard.user_id), guard)

    def test_fixed_fee_display_name(self):
        fee = self.env.ref("uth_parking.fee").with_user(self.staff)
        self.assertNotIn("parking.config", fee.display_name)
        self.assertEqual(fee.fee, 5000)
