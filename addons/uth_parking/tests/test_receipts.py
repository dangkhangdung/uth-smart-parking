import re
from datetime import datetime

from lxml import html

from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestParkingReceipts(TransactionCase):
    def test_print_batch_has_one_layout_and_payment_per_ticket(self):
        staff = self.env["res.users"].create({
            "name": "Bảo vệ in vé",
            "login": "uth-test-print-guard",
            "group_ids": [Command.set([self.env.ref("uth_parking.group_parking_staff").id])],
        })
        zone = self.env["parking.zone"].create({
            "name": "Khu in phiếu", "code": "PRINT", "capacity": 3,
        })
        model = self.env["parking.ticket"]
        entry = datetime(2026, 2, 28, 16, 55)
        parked, paid, cancelled = [
            model._new_ticket(self.env["parking.vehicle"].create({"plate": plate}), zone, staff.id, entry, 5000)
            for plate in ("59-A1 572.81", "59-A1 572.82", "59-MĐ1 572.83")
        ]
        paid._finish("transfer", staff.id, datetime(2026, 2, 28, 17, 5))
        cancelled.with_user(staff)._cancel("Biển số nhập nhầm")
        document, _ = self.env["ir.actions.report"].with_user(staff)._render_qweb_html(
            "uth_parking.action_ticket_print", (parked | paid | cancelled).ids
        )
        for tag in ("html", "head", "body", "main"):
            self.assertEqual(len(re.findall(rb"<" + tag.encode() + rb"(?:>|\s)", document)), 1)
        pages = html.fromstring(document).xpath(
            "//main/div[contains(concat(' ', normalize-space(@class), ' '), ' uth-ticket-sheet ')]"
        )
        self.assertEqual(len(pages), 3)
        parked_text, paid_text, cancelled_text = [" ".join(page.text_content().split()) for page in pages]
        self.assertIn("23:55 28/02/2026", parked_text)
        self.assertIn("Phí gửi xe dự kiến: 5.000 VNĐ", parked_text)
        self.assertNotIn("Số tiền đã thu", parked_text)
        self.assertNotIn("Giờ ra", parked_text)
        self.assertIn("00:05 01/03/2026", paid_text)
        self.assertIn("Đã trả xe", paid_text)
        self.assertIn("Phương thức: Chuyển khoản", paid_text)
        self.assertIn("Số tiền đã thu: 5.000 VNĐ", paid_text)
        self.assertIn("Đã hủy", cancelled_text)
        self.assertIn("Số tiền đã thu: 0 VNĐ", cancelled_text)
        self.assertNotIn("5.000 VNĐ", cancelled_text)
        self.assertNotIn("Phương thức", cancelled_text)

    def test_singleton_fee_record_uses_vietnamese_display_name(self):
        fee = self.env.ref("uth_parking.fee")
        self.assertEqual(fee.display_name, "Phí gửi xe máy")
        self.assertEqual(fee.fee, 5000)
