from datetime import datetime, timedelta
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestReportingScope(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.staff = cls.env["res.users"].create({
            "name": "Nhân viên kiểm thử nguồn dữ liệu",
            "login": "uth-test-reporting-source",
            "group_ids": [Command.set([cls.env.ref("uth_parking.group_parking_staff").id])],
        })
        cls.zone = cls.env["parking.zone"].create({"name": "Khu đối soát", "code": "SRC", "capacity": 2})
        cls.ticket_model = cls.env["parking.ticket"]
        cls.payment_model = cls.env["parking.payment"]

    def create_ticket(self, number, source, at, *, method=None, note=None, actor=None):
        actor = actor or self.staff
        vehicle = self.env["parking.vehicle"].create({"plate": f"62A1{number:05}"})
        entry = at - timedelta(minutes=1) if method else at
        ticket = self.ticket_model._new_ticket(
            vehicle, self.zone, actor.id, entry, 5000, note, source=source,
        )
        if method:
            ticket._finish(method, self.staff.id, at)
        return ticket

    def test_scope_matches_dashboard_revenue_visits_and_details(self):
        local_now = datetime(2026, 6, 15, 12, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
        at = datetime(2026, 6, 15, 2)
        operation = self.create_ticket(1, "operation", at, method="cash")
        demo = self.create_ticket(2, "demo", at, method="transfer")
        unknown = self.create_ticket(3, "unknown", at, method="cash")
        cancelled = self.create_ticket(4, "operation", at)
        cancelled.with_user(self.staff)._cancel("Hủy thử")
        tickets = self.ticket_model.with_user(self.staff)
        payments = self.payment_model.with_user(self.staff)
        fixtures = [
            ("operation", operation | cancelled, operation.payment_ids, 1, 1),
            ("demo", demo, demo.payment_ids, 0, 0),
            ("unknown", unknown, unknown.payment_ids, 1, 0),
            ("all", operation | demo | unknown | cancelled, operation.payment_ids | demo.payment_ids | unknown.payment_ids, 2, 1),
        ]

        with (
            patch("odoo.addons.uth_parking.models.dashboard.datetime", wraps=datetime) as dashboard_clock,
            patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as reports_clock,
        ):
            dashboard_clock.now.return_value = local_now
            reports_clock.now.return_value = local_now
            for source, expected_tickets, expected_payments, cash, cancelled_count in fixtures:
                with self.subTest(source=source):
                    dashboard = tickets.dashboard_data(source=source)
                    self.assertEqual(dashboard["today_in"], len(expected_tickets))
                    self.assertEqual(dashboard["today_out"], len(expected_payments))
                    self.assertEqual(dashboard["revenue_today"], 5000 * len(expected_payments))
                    self.assertEqual({row["id"] for row in dashboard["recent_payments"]}, set(expected_payments.ids))
                    summary = payments.revenue_summary("today", source=source)
                    self.assertEqual(summary["totals"]["cash"], 5000 * cash)
                    self.assertEqual(summary["totals"]["transfer"], 5000 * (len(expected_payments) - cash))
                    self.assertEqual(summary["totals"]["total"], dashboard["revenue_today"])
                    visits = tickets.visits_summary("today", source=source)
                    self.assertEqual(visits["totals"]["total"], len(expected_tickets))
                    self.assertEqual(visits["totals"]["cancelled"], cancelled_count)
                    for advanced in (False, True):
                        details = payments.open_revenue_details("today", advanced, source=source)
                        visits_details = tickets.open_visits_details("today", advanced, source=source)
                        self.assertEqual(set(payments.search(details["domain"]).ids), set(expected_payments.ids))
                        self.assertEqual(set(tickets.search(visits_details["domain"]).ids), set(expected_tickets.ids))
                        self.assertIn(summary["source_label"], details["name"])
                        self.assertIn("15/06/2026", details["name"])
            self.assertEqual(payments.revenue_summary("all")["totals"]["total"], 5000)
            with self.assertRaises(ValidationError):
                payments.open_revenue_details("all", source=["demo"])
            with self.assertRaises(ValidationError):
                tickets.dashboard_data(source="guessed")

    def test_dashboard_history_keeps_rolling_period_and_source(self):
        local = ZoneInfo("Asia/Ho_Chi_Minh")
        local_now = datetime(2026, 6, 15, 12, tzinfo=local)
        day_start_utc = datetime(2026, 6, 14, 17)
        inside = {
            offset: self.create_ticket(i, "demo", day_start_utc - timedelta(days=offset), method="cash")
            for i, offset in enumerate((0, 6, 7, 29, 30, 89, 90), 1)
        }
        self.create_ticket(8, "operation", day_start_utc, method="transfer")
        self.create_ticket(9, "demo", day_start_utc + timedelta(days=1), method="transfer")
        tickets = self.ticket_model.with_user(self.staff)
        payments = self.payment_model.with_user(self.staff)

        with (
            patch("odoo.addons.uth_parking.models.dashboard.datetime", wraps=datetime) as dashboard_clock,
            patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as reports_clock,
        ):
            dashboard_clock.now.return_value = local_now
            reports_clock.now.return_value = local_now
            for days, period in ((7, "week"), (30, "recent_30"), (90, "recent_90")):
                with self.subTest(days=days):
                    expected = {visit.payment_ids.id for offset, visit in inside.items() if offset < days}
                    dashboard = tickets.dashboard_data(days=days, source="demo")
                    action = payments.open_revenue_details(period, source="demo")
                    self.assertEqual({row["id"] for row in dashboard["recent_payments"]}, expected)
                    self.assertEqual(set(payments.search(action["domain"]).ids), expected)
                    self.assertIn("Trình diễn", action["name"])

    def test_demo_and_unverified_parked_tickets_keep_counting_toward_capacity(self):
        at = datetime(2026, 6, 15, 2)
        self.create_ticket(1, "demo", at)
        unknown = self.create_ticket(2, "unknown", at)
        tickets = self.ticket_model.with_user(self.staff)

        data = tickets.dashboard_data()
        self.assertEqual((data["occupied_in_scope"], data["occupied"]), (0, 2))
        self.assertEqual(data["free"], data["capacity"] - 2)
        zone = next(zone for zone in data["zones"] if zone["id"] == self.zone.id)
        self.assertEqual(zone["free_count"], 0)
        self.assertEqual(tickets.dashboard_data(source="demo")["occupied_in_scope"], 1)
        with self.assertRaisesRegex(UserError, "đã đầy"), self.env.cr.savepoint():
            tickets._check_in("62A100003", self.zone.id, True)
        unknown.with_user(self.staff)._cancel("Hủy thử")
        ticket = tickets._check_in("62A100003", self.zone.id, True)
        self.assertEqual(ticket.data_source, "operation")
        self.assertEqual(tickets.dashboard_data()["occupied_in_scope"], 1)
        self.assertEqual(self.zone.free_count, 0)

    def test_upgrade_marks_only_exact_demo_marker_without_changing_payment(self):
        at = datetime(2026, 6, 15, 2)
        users = self.env["res.users"].with_context(active_test=False)
        demo_actor = users.search([("login", "=", "parking.staff")], limit=1) or users.create({
            "name": "Bảo vệ Demo", "login": "parking.staff",
            "group_ids": [Command.set([self.env.ref("uth_parking.group_parking_staff").id])],
        })
        demo = self.create_ticket(1, "unknown", at, method="cash", note="Dữ liệu trình diễn", actor=demo_actor)
        human = self.create_ticket(2, "unknown", at, method="cash", note="Dữ liệu trình diễn")
        unknown = self.create_ticket(3, "unknown", at, method="transfer", note="Dữ liệu trình diễn?", actor=demo_actor)
        operation = self.create_ticket(4, "operation", at, method="cash", note="Dữ liệu trình diễn", actor=demo_actor)
        payments_before = (demo | human | unknown | operation).payment_ids
        baseline = payments_before.read(["ticket_id", "amount", "paid_at", "method"])
        script = Path(__file__).resolve().parents[1] / "migrations" / "19.0.1.1.0" / "post-migrate.py"
        spec = spec_from_file_location("parking_source_migration", script)
        module = module_from_spec(spec)
        spec.loader.exec_module(module)

        params = self.env["ir.config_parameter"]
        params.set_param("uth_parking.demo_seeded", "0")
        self.env.flush_all()
        module.migrate(self.env.cr, "19.0.1.0.0")
        self.env.invalidate_all()
        self.assertEqual(demo.data_source, "unknown")
        params.set_param("uth_parking.demo_seeded", "1")
        self.env.flush_all()
        module.migrate(self.env.cr, "19.0.1.0.0")
        module.migrate(self.env.cr, "19.0.1.0.0")
        self.env.invalidate_all()
        self.assertEqual(demo.data_source, "demo")
        self.assertEqual(demo.payment_ids.data_source, "demo")
        self.assertEqual(human.payment_ids.data_source, "unknown")
        self.assertEqual(unknown.payment_ids.data_source, "unknown")
        self.assertEqual(operation.payment_ids.data_source, "operation")
        self.assertEqual(payments_before.read(["ticket_id", "amount", "paid_at", "method"]), baseline)

    def test_reporting_keeps_leap_day_and_respects_vietnam_midnight(self):
        self.create_ticket(1, "operation", datetime(2024, 2, 28, 16, 59, 59), method="cash")
        self.create_ticket(2, "operation", datetime(2024, 2, 28, 17), method="transfer")
        self.create_ticket(3, "operation", datetime(2024, 2, 29, 17), method="transfer")
        payment = self.payment_model.with_user(self.staff)
        local_now = datetime(2024, 3, 1, 8, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))

        with patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as clock:
            clock.now.return_value = local_now
            february = payment.revenue_summary("previous_month")
            self.assertEqual(february["totals"]["total"], 10000)
            self.assertEqual([row["label"] for row in february["rows"]], ["29/02/2024", "28/02/2024"])
            self.assertEqual(payment.revenue_summary("today")["totals"]["transfer"], 5000)


    def test_year_boundary_and_overnight_visits_use_local_timestamps(self):
        old = self.create_ticket(1, "operation", datetime(2026, 12, 31, 16, 59, 59))
        old._finish("cash", self.staff.id, datetime(2026, 12, 31, 17, 0))
        new = self.create_ticket(2, "operation", datetime(2026, 12, 31, 17, 0))
        new._finish("transfer", self.staff.id, datetime(2026, 12, 31, 17, 1))
        payment = self.payment_model.with_user(self.staff)
        tickets = self.ticket_model.with_user(self.staff)
        local_now = datetime(2027, 1, 1, 8, tzinfo=ZoneInfo("Asia/Ho_Chi_Minh"))
        with (
            patch("odoo.addons.uth_parking.models.reports.datetime", wraps=datetime) as reports_clock,
            patch("odoo.addons.uth_parking.models.dashboard.datetime", wraps=datetime) as dashboard_clock,
        ):
            reports_clock.now.return_value = local_now
            dashboard_clock.now.return_value = local_now
            self.assertEqual(tickets.visits_summary("previous_month")["totals"]["done"], 1)
            self.assertEqual(tickets.visits_summary("today")["totals"]["done"], 1)
            self.assertEqual(payment.revenue_summary("previous_month")["totals"]["total"], 0)
            self.assertEqual(payment.revenue_summary("today")["totals"]["total"], 10000)
            dashboard = tickets.dashboard_data()
            self.assertEqual((dashboard["today_in"], dashboard["today_out"], dashboard["revenue_today"]), (1, 2, 10000))
