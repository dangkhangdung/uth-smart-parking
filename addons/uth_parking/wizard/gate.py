from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from ..models.parking import METHODS, plate_key, require_group
from .vehicle_catalog import MODEL_OPTIONS, VEHICLE_OPTIONS


def lock_confirmation(wizard):
    # Lock the wizard before reading its receipt, including same-record browser retries.
    if not wizard.try_lock_for_update(allow_referencing=True):
        raise UserError(_("Lượt này đang được xử lý. Hãy chờ kết quả rồi kiểm tra lại."))
    wizard.invalidate_recordset()
    return wizard.sudo()


class ParkingGateIn(models.TransientModel):
    _name = "parking.gate.in"
    _description = "Xe vào"

    plate = fields.Char(required=True, string="Biển số")
    vehicle_id = fields.Many2one("parking.vehicle", compute="_compute_vehicle", string="Xe đã đăng ký")
    existing_vehicle_active = fields.Boolean(related="vehicle_id.active")
    existing_brand = fields.Char(related="vehicle_id.brand", string="Hãng xe đã lưu")
    existing_model = fields.Char(related="vehicle_id.model_name", string="Dòng xe đã lưu")
    zone_id = fields.Many2one("parking.zone", required=True, domain=[("active", "=", True)], string="Khu vực")
    zone_free_count = fields.Integer(related="zone_id.free_count", string="Chỗ còn trống")
    allow_create = fields.Boolean(default=True, string="Tạo hồ sơ xe mới")
    brand = fields.Selection(VEHICLE_OPTIONS, string="Hãng hoặc dòng xe")
    other_brand = fields.Char(string="Tên hãng xe", size=80)
    note = fields.Text(string="Ghi chú")
    confirmed_ticket_id = fields.Many2one("parking.ticket", readonly=True, copy=False, groups="base.group_system")

    @api.depends("plate")
    def _compute_display_name(self):
        for wizard in self:
            wizard.display_name = wizard.plate or _("Xe vào")

    @api.depends("plate")
    def _compute_vehicle(self):
        for wizard in self:
            try:
                key = plate_key(wizard.env, wizard.plate)
                wizard.vehicle_id = self.env["parking.vehicle"].with_context(active_test=False).search(
                    [("plate", "=", key)], limit=1
                )
            except ValidationError:
                wizard.vehicle_id = False

    @api.onchange("plate")
    def _clear_new_brand_for_registered_vehicle(self):
        if self.vehicle_id:
            self.brand = False
            self.other_brand = False

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        require_group(self.env)
        processed = lock_confirmation(self)
        if processed.confirmed_ticket_id:
            ticket = processed.confirmed_ticket_id
            if ticket.plate != plate_key(self.env, self.plate) or ticket.zone_id != self.zone_id:
                raise UserError(_("Biểu mẫu này thuộc vé %s. Hãy mở lượt Xe vào mới để tiếp tục.", ticket.name))
            messages = {
                "done": _("Vé %s đã trả xe. Vui lòng mở lượt nhận xe mới.", ticket.name),
                "cancelled": _("Vé %s đã hủy. Vui lòng mở lượt nhận xe mới.", ticket.name),
                "parked": _("Vé %s đang gửi. Hệ thống đã ghi nhận lượt này trước đó.", ticket.name),
            }
            return self._notice(_("Lượt này đã được xử lý"), messages[ticket.state],
                                "uth_parking.action_gate_in", level="warning")

        brand, model_name = MODEL_OPTIONS.get(self.brand, (self.brand, False))
        if brand == "other":
            brand = (self.other_brand or "").strip()
            if not brand and self.allow_create and not self.vehicle_id:
                raise ValidationError(_("Nhập tên hãng xe hoặc để trống lựa chọn hãng."))
        ticket = self.env["parking.ticket"]._check_in(
            self.plate, self.zone_id.id, self.allow_create, self.note, brand=brand, model_name=model_name
        )
        processed.confirmed_ticket_id = ticket
        return self._receipt(ticket)

    def _receipt(self, ticket):
        return self._notice(_("Đã nhận xe"), _("Vé %s — %s", ticket.name, ticket.plate), "uth_parking.action_gate_in")

    @api.model
    def _notice(self, title, message, action_id, *, level="success"):
        return {"type": "ir.actions.client", "tag": "display_notification", "params": {
            "title": title, "message": message, "type": level, "sticky": False,
            "next": {**self.env.ref(action_id)._get_action_dict(), "target": "main"},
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
    confirmed_ticket_id = fields.Many2one("parking.ticket", readonly=True, copy=False, groups="base.group_system")

    @api.depends("query")
    def _compute_display_name(self):
        for wizard in self:
            wizard.display_name = wizard.query or _("Xe ra")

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
        processed = self.sudo()
        if processed.confirmed_ticket_id:
            processed.confirmed_ticket_id = False
        return {**self.env.ref("uth_parking.action_gate_out")._get_action_dict(),
                "res_id": self.id, "target": "main"}

    def action_confirm(self):
        self.ensure_one()
        self.check_access("write")
        require_group(self.env)
        processed = lock_confirmation(self)
        if processed.confirmed_ticket_id:
            ticket = processed.confirmed_ticket_id
            field, value = self.env["parking.ticket"]._lookup_key(self.query)
            if ticket.id != self.ticket_id.id or ticket[field] != value or ticket.method != self.method:
                raise UserError(_("Biểu mẫu này thuộc vé %s. Vui lòng tra cứu lại trước khi thu tiền.", ticket.name))
            return self.env["parking.gate.in"]._notice(
                _("Vé đã thanh toán"),
                _("Vé %s đã được thanh toán trước đó. Không thu thêm tiền.", ticket.name),
                "uth_parking.action_gate_out", level="warning",
            )
        if not self.received:
            raise UserError(_("Xác nhận đã nhận đủ tiền trước khi trả xe."))
        ticket = self.env["parking.ticket"]._find_parked(self.query)
        if ticket != self.ticket_id:
            raise UserError(_("Hãy tra cứu và kiểm tra lại thông tin vé."))
        ticket._check_out(self.method)
        processed.confirmed_ticket_id = ticket
        return self._receipt(ticket)

    def _receipt(self, ticket):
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
