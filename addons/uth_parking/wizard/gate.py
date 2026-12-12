from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..models.parking import METHODS, plate_key


class ParkingGateIn(models.TransientModel):
    _name = "parking.gate.in"
    _description = "Xe vào"

    plate = fields.Char(required=True, string="Biển số")
    vehicle_id = fields.Many2one("parking.vehicle", compute="_compute_vehicle", string="Xe đã đăng ký")
    zone_id = fields.Many2one("parking.zone", required=True, domain=[("active", "=", True)], string="Khu vực")
    allow_create = fields.Boolean(default=True, string="Tạo nhanh xe nếu chưa có")
    note = fields.Text(string="Ghi chú")

    @api.depends("plate")
    def _compute_vehicle(self):
        for wizard in self:
            try:
                key = plate_key(wizard.plate)
                wizard.vehicle_id = self.env["parking.vehicle"].search([("plate", "=", key)], limit=1)
            except ValidationError:
                wizard.vehicle_id = False

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        ticket = self.env["parking.ticket"]._check_in(self.plate, self.zone_id.id, self.allow_create, self.note)
        return self._notice(_("Đã nhận xe"), _("Vé %s — %s", ticket.name, ticket.plate), "uth_parking.action_gate_in")

    @api.model
    def _notice(self, title, message, action_id):
        return {"type": "ir.actions.client", "tag": "display_notification", "params": {
            "title": title, "message": message, "type": "success", "sticky": False,
            "next": self.env.ref(action_id)._get_action_dict(),
        }}


class ParkingGateOut(models.TransientModel):
    _name = "parking.gate.out"
    _description = "Xe ra"

    query = fields.Char(required=True, string="Biển số hoặc mã vé")
    ticket_id = fields.Many2one("parking.ticket", readonly=True, string="Vé")
    plate = fields.Char(related="ticket_id.plate", string="Biển số")
    zone_id = fields.Many2one(related="ticket_id.zone_id", string="Khu vực")
    entry_at = fields.Datetime(related="ticket_id.entry_at", string="Giờ vào")
    stay_minutes = fields.Integer(related="ticket_id.stay_minutes", string="Đã gửi (phút)")
    fee = fields.Integer(related="ticket_id.fee", string="Cần thu (VNĐ)")
    estimated_exit_at = fields.Datetime(readonly=True, string="Thời điểm tra cứu")
    method = fields.Selection(METHODS, string="Phương thức thanh toán")
    received = fields.Boolean(string="Đã nhận đủ tiền")

    @api.onchange("query")
    def _onchange_query(self):
        self.ticket_id = False
        self.received = False
        self.method = False

    def action_find(self):
        self.ensure_one()
        self.check_access("write")
        ticket = self.env["parking.ticket"]._find_parked(self.query)
        self.write({"ticket_id": ticket.id, "estimated_exit_at": fields.Datetime.now(),
                    "received": False, "method": False})
        return {"type": "ir.actions.act_window", "res_model": self._name, "res_id": self.id,
                "name": _("Xác nhận xe ra"), "view_mode": "form", "views": [(False, "form")], "target": "current"}

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        if not self.received:
            raise UserError(_("Xác nhận đã nhận đủ tiền trước khi trả xe."))
        ticket = self.env["parking.ticket"]._find_parked(self.query)
        if ticket != self.ticket_id:
            raise UserError(_("Hãy tra cứu và kiểm tra lại thông tin vé."))
        ticket._check_out(self.method)
        return self.env["parking.gate.in"]._notice(
            _("Đã trả xe"), _("Đã thanh toán vé %s.", ticket.name), "uth_parking.action_gate_out")


class ParkingGateCancel(models.TransientModel):
    _name = "parking.gate.cancel"
    _description = "Hủy vé gửi xe"

    ticket_id = fields.Many2one("parking.ticket", required=True, string="Vé")
    reason = fields.Text(required=True, string="Lý do")

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        self.ticket_id._cancel(self.reason)
        return {"type": "ir.actions.act_window_close"}
