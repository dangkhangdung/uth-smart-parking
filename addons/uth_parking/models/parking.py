import re

from odoo import Command, _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import SQL

METHODS = [("cash", "Tiền mặt"), ("transfer", "Chuyển khoản")]
STATES = [("parked", "Đang gửi"), ("done", "Đã hoàn tất"), ("cancelled", "Đã hủy")]
STAFF = "uth_parking.group_parking_staff"
ADMIN = "uth_parking.group_parking_admin"


def plate_key(value):
    key = re.sub(r"[.\-\s]+", "", (value or "").upper())
    if not re.fullmatch(r"[0-9]{2}[A-Z][0-9A-Z][0-9]{4,5}", key):
        raise ValidationError(_("Biển số xe máy không hợp lệ. Ví dụ: 59-A1 123.45."))
    return key


def require_group(env, group=STAFF):
    if not env.user.has_group(group):
        raise AccessError(env._("Bạn không có quyền thực hiện thao tác này."))


def serialize(record):
    """A write on the coordination row detects stale repeatable-read snapshots."""
    record.ensure_one()
    record.flush_recordset(["revision"])
    record.env.cr.execute(SQL("UPDATE %s SET revision = COALESCE(revision, 0) + 1 WHERE id = %s",
                              SQL.identifier(record._table), record.id))
    if record.env.cr.rowcount != 1:
        raise UserError(_("Bản ghi không còn tồn tại."))
    record.invalidate_recordset()


class ParkingStudent(models.Model):
    _name = "parking.student"
    _description = "Sinh viên"
    _rec_name = "name"

    partner_id = fields.Many2one("res.partner", required=True, ondelete="restrict", string="Liên hệ")
    name = fields.Char(related="partner_id.name", store=True, index=True, string="Họ và tên")
    phone = fields.Char(related="partner_id.phone", readonly=False, string="Điện thoại")
    email = fields.Char(related="partner_id.email", readonly=False)
    code = fields.Char(required=True, index=True, string="Mã sinh viên")
    class_name = fields.Char(string="Lớp")
    faculty = fields.Char(string="Khoa")
    active = fields.Boolean(default=True, string="Hoạt động")
    vehicle_ids = fields.One2many("parking.vehicle", "student_id", string="Xe máy")
    ticket_ids = fields.One2many("parking.ticket", "student_id", string="Lịch sử gửi xe")
    _unique_code = models.Constraint("UNIQUE(code)", "Mã sinh viên đã tồn tại.")

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([{**v, "code": self._code(v.get("code"))} for v in vals_list])

    def write(self, vals):
        if "code" in vals:
            vals = {**vals, "code": self._code(vals["code"])}
        return super().write(vals)

    @api.model
    def _code(self, value):
        value = (value or "").strip().upper()
        if not value:
            raise ValidationError(_("Cần nhập mã sinh viên."))
        return value


class ParkingVehicle(models.Model):
    _name = "parking.vehicle"
    _description = "Xe máy"
    _rec_name = "plate"

    plate = fields.Char(required=True, index=True, string="Biển số")
    student_id = fields.Many2one("parking.student", string="Chủ phương tiện", ondelete="restrict", groups=ADMIN)
    brand = fields.Char(string="Hãng xe")
    model_name = fields.Char(string="Dòng xe")
    color = fields.Char(string="Màu")
    note = fields.Text(string="Ghi chú")
    active = fields.Boolean(default=True, string="Hoạt động")
    ticket_ids = fields.One2many("parking.ticket", "vehicle_id", string="Lịch sử gửi xe")
    parked = fields.Boolean(compute="_compute_parked", string="Đang gửi")
    revision = fields.Integer(copy=False)
    _unique_plate = models.Constraint("UNIQUE(plate)", "Biển số xe đã tồn tại.")

    @api.depends("ticket_ids.state")
    def _compute_parked(self):
        parked = set(self.env["parking.ticket"].search([("vehicle_id", "in", self.ids), ("state", "=", "parked")]).vehicle_id.ids)
        for record in self:
            record.parked = record.id in parked

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([{**v, "plate": plate_key(v.get("plate"))} for v in vals_list])

    def write(self, vals):
        if "plate" in vals or vals.get("active") is False:
            self.check_access("write")
            for vehicle in self.sorted("id"):
                serialize(vehicle)
                if vehicle.parked:
                    raise ValidationError(_("Không thể đổi biển số hoặc lưu trữ xe đang gửi."))
        if "plate" in vals:
            vals = {**vals, "plate": plate_key(vals["plate"])}
        return super().write(vals)


class ParkingZone(models.Model):
    _name = "parking.zone"
    _description = "Khu vực bãi xe"
    _order = "code"

    code = fields.Char(required=True, index=True, string="Mã khu vực")
    name = fields.Char(required=True, string="Khu vực")
    active = fields.Boolean(default=True, string="Hoạt động")
    capacity = fields.Integer(required=True, string="Sức chứa")
    revision = fields.Integer(copy=False)
    parked_count = fields.Integer(compute="_compute_occupancy", string="Đang gửi")
    free_count = fields.Integer(compute="_compute_occupancy", string="Còn trống")
    usage = fields.Float(compute="_compute_occupancy", digits=(6, 1), string="Sử dụng (%)")
    ticket_ids = fields.One2many("parking.ticket", "zone_id", string="Vé")
    _positive_capacity = models.Constraint("CHECK(capacity > 0)", "Sức chứa phải lớn hơn 0.")
    _unique_code = models.Constraint("UNIQUE(code)", "Mã khu vực đã tồn tại.")

    @api.depends("ticket_ids.state", "capacity")
    def _compute_occupancy(self):
        groups = self.env["parking.ticket"]._read_group(
            [("state", "=", "parked"), ("zone_id", "in", self.ids)], ["zone_id"], ["__count"]
        )
        counts = {zone.id: count for zone, count in groups}
        for zone in self:
            count = counts.get(zone.id, 0)
            zone.parked_count = count
            zone.free_count = zone.capacity - count
            zone.usage = 100 * count / zone.capacity if zone.capacity else 0

    def write(self, vals):
        if {"capacity", "active"} & vals.keys():
            self.check_access("write")
            for zone in self.sorted("id"):
                serialize(zone)
                count = self.env["parking.ticket"].search_count([("zone_id", "=", zone.id), ("state", "=", "parked")])
                if vals.get("capacity", zone.capacity) < count:
                    raise ValidationError(_("Sức chứa mới thấp hơn số xe đang gửi."))
                if count and vals.get("active") is False:
                    raise ValidationError(_("Khu vực vẫn còn xe đang gửi."))
        return super().write(vals)


class ParkingConfig(models.Model):
    _name = "parking.config"
    _description = "Cấu hình phí gửi xe"

    fee = fields.Integer(required=True, default=5000, string="Phí mỗi lượt (VNĐ)")
    _positive_fee = models.Constraint("CHECK(fee > 0)", "Phí gửi xe phải lớn hơn 0.")


class ParkingOperator(models.Model):
    _name = "parking.operator"
    _description = "Nhân sự bãi xe"

    employee_id = fields.Many2one("hr.employee", required=True, ondelete="restrict", string="Nhân viên")
    name = fields.Char(compute="_compute_name", inverse="_inverse_name", store=True, string="Họ và tên")
    user_id = fields.Many2one("res.users", ondelete="restrict", string="Tài khoản Odoo")
    active = fields.Boolean(default=True, string="Hoạt động")
    _unique_employee = models.Constraint("UNIQUE(employee_id)", "Nhân viên đã có trong danh sách bãi xe.")
    _unique_user = models.Constraint("UNIQUE(user_id)", "Tài khoản đã liên kết với nhân viên bãi xe.")

    @api.depends("employee_id.name")
    def _compute_name(self):
        for operator in self:
            operator.name = operator.employee_id.sudo().name

    def _inverse_name(self):
        for operator in self:
            operator.employee_id.sudo().name = operator._validated_name(operator.name)

    @api.model
    def _validated_name(self, value):
        name = (value or "").strip()
        if not name:
            raise ValidationError(_("Cần nhập họ và tên nhân viên bãi xe."))
        return name

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        records = []
        for vals in vals_list:
            vals = dict(vals)
            if vals.get("employee_id"):
                if not self.env.su:
                    raise AccessError(_("Không được gán trực tiếp hồ sơ nhân sự."))
            else:
                vals["employee_id"] = self.env["hr.employee"].sudo().create({
                    "name": self._validated_name(vals.pop("name", None)),
                }).id
            records.append(vals)
        return super().create(records)

    def write(self, vals):
        if "employee_id" in vals and not self.env.su:
            raise AccessError(_("Không được đổi liên kết hồ sơ nhân sự."))
        return super().write(vals)


class ParkingTicket(models.Model):
    _name = "parking.ticket"
    _description = "Vé gửi xe"
    _order = "entry_at desc, id desc"

    name = fields.Char(required=True, readonly=True, index=True, copy=False, string="Mã vé")
    plate = fields.Char(required=True, readonly=True, index=True, string="Biển số")
    vehicle_id = fields.Many2one("parking.vehicle", required=True, ondelete="restrict", index=True, string="Xe máy")
    student_id = fields.Many2one("parking.student", ondelete="restrict", index=True, string="Chủ phương tiện", groups=ADMIN)
    zone_id = fields.Many2one("parking.zone", required=True, ondelete="restrict", index=True, string="Khu vực")
    entry_at = fields.Datetime(required=True, index=True, string="Giờ vào")
    exit_at = fields.Datetime(index=True, string="Giờ ra")
    stay_minutes = fields.Integer(compute="_compute_stay", string="Thời gian gửi (phút)")
    fee = fields.Integer(required=True, aggregator=None, string="Phí (VNĐ)")
    entry_by = fields.Many2one("res.users", required=True, ondelete="restrict", string="Nhân viên nhận xe")
    exit_by = fields.Many2one("res.users", ondelete="restrict", string="Nhân viên trả xe")
    method = fields.Selection(METHODS, string="Thanh toán")
    state = fields.Selection(STATES, required=True, default="parked", index=True, string="Trạng thái")
    note = fields.Text(string="Ghi chú")
    cancel_reason = fields.Text(string="Lý do hủy")
    cancelled_by = fields.Many2one("res.users", ondelete="restrict", string="Người hủy")
    cancelled_at = fields.Datetime(string="Thời điểm hủy")
    invoice_id = fields.Many2one("account.move", ondelete="restrict", string="Hóa đơn", groups="account.group_account_invoice")
    payment_ids = fields.One2many("parking.payment", "ticket_id", string="Giao dịch", groups=ADMIN)
    revision = fields.Integer(copy=False)
    _unique_number = models.Constraint("UNIQUE(name)", "Mã vé bị trùng.")
    _active_vehicle = models.UniqueIndex("(vehicle_id) WHERE state = 'parked'", "Xe đã có vé đang gửi.")
    _positive_fee = models.Constraint("CHECK(fee > 0)", "Phí phải lớn hơn 0.")
    _done_details = models.Constraint(
        "CHECK(state <> 'done' OR (exit_at IS NOT NULL AND exit_at >= entry_at AND exit_by IS NOT NULL AND method IS NOT NULL))",
        "Vé hoàn tất cần có giờ ra, nhân viên và phương thức thanh toán.",
    )

    @api.depends("entry_at", "exit_at")
    def _compute_stay(self):
        now = fields.Datetime.now()
        for rec in self:
            rec.stay_minutes = max(0, int(((rec.exit_at or now) - rec.entry_at).total_seconds() // 60)) if rec.entry_at else 0

    @api.model
    def _check_in(self, plate, zone_id, allow_create, note=None):
        require_group(self.env)
        plate = plate_key(plate)
        zone = self.env["parking.zone"].sudo().browse(zone_id).exists()
        if not zone:
            raise UserError(_("Chọn khu vực giữ xe."))
        serialize(zone)
        if not zone.active:
            raise UserError(_("Khu vực đã ngừng hoạt động."))
        vehicle = self.env["parking.vehicle"].sudo().with_context(active_test=False).search([("plate", "=", plate)], limit=1)
        if not vehicle and not allow_create:
            raise UserError(_("Chưa có biển số này. Chọn tạo nhanh xe máy để tiếp tục."))
        if not vehicle:
            vehicle = self.env["parking.vehicle"].sudo().create({"plate": plate})
        serialize(vehicle)
        if not vehicle.active:
            raise UserError(_("Xe đã lưu trữ. Hãy yêu cầu quản trị viên khôi phục hồ sơ xe."))
        tickets = self.sudo()
        if tickets.search_count([("vehicle_id", "=", vehicle.id), ("state", "=", "parked")]):
            raise UserError(_("Xe này đã có vé đang gửi."))
        if tickets.search_count([("zone_id", "=", zone.id), ("state", "=", "parked")]) >= zone.capacity:
            raise UserError(_("Khu vực đã đầy. Hãy chọn khu vực khác."))
        return tickets._new_ticket(vehicle, zone, self.env.uid, fields.Datetime.now(), self.env.ref("uth_parking.fee").sudo().fee, note)

    @api.model
    def _new_ticket(self, vehicle, zone, user_id, entry, fee, note=None):
        return self.create({
            "name": self.env["ir.sequence"].next_by_code("parking.ticket"),
            "vehicle_id": vehicle.id, "plate": vehicle.plate, "student_id": vehicle.student_id.id,
            "zone_id": zone.id, "entry_at": entry, "entry_by": user_id, "fee": fee, "note": note,
        })

    @api.model
    def _find_parked(self, query):
        require_group(self.env)
        query = (query or "").strip().upper()
        if re.fullmatch(r"UTH-[0-9]+", query):
            domain = [("name", "=", query)]
        else:
            domain = [("vehicle_id.plate", "=", plate_key(query))]
        ticket = self.search([("state", "=", "parked")] + domain, limit=1)
        if not ticket:
            raise UserError(_("Không tìm thấy vé đang gửi. Vé có thể đã được trả hoặc hủy."))
        return ticket

    def _check_out(self, method):
        self.ensure_one()
        require_group(self.env)
        if method not in dict(METHODS):
            raise ValidationError(_("Phương thức thanh toán không hợp lệ."))
        ticket = self.sudo()
        serialize(ticket.zone_id)
        serialize(ticket)
        if ticket.state != "parked":
            raise UserError(_("Vé đã hoàn tất hoặc đã hủy."))
        ticket._finish(method, self.env.uid, fields.Datetime.now())

    def _finish(self, method, user_id, paid_at):
        self.ensure_one()
        self.env["parking.payment"].create({
            "name": self.env["ir.sequence"].next_by_code("parking.payment"),
            "ticket_id": self.id, "amount": self.fee, "method": method,
            "paid_at": paid_at, "collected_by": user_id,
        })
        self.write({"state": "done", "method": method, "exit_at": paid_at, "exit_by": user_id})
        self.flush_recordset(["state"])

    def _cancel(self, reason):
        self.ensure_one()
        require_group(self.env, ADMIN)
        if not (reason or "").strip():
            raise ValidationError(_("Cần nhập lý do hủy vé."))
        ticket = self.sudo()
        serialize(ticket.zone_id)
        serialize(ticket)
        if ticket.state != "parked":
            raise UserError(_("Chỉ hủy được vé đang gửi."))
        ticket.write({"state": "cancelled", "cancel_reason": reason.strip(),
                      "cancelled_at": fields.Datetime.now(), "cancelled_by": self.env.uid})

    def action_create_invoice(self):
        self.ensure_one()
        require_group(self.env, ADMIN)
        require_group(self.env, "account.group_account_invoice")
        ticket = self.sudo()
        serialize(ticket)
        if ticket.state != "done" or not ticket.student_id:
            raise UserError(_("Cần vé đã thanh toán và có liên hệ để lập hóa đơn nháp."))
        moves = self.env["account.move"]
        if not ticket.invoice_id:
            journal = self.env["account.journal"].search([("type", "=", "sale"), ("company_id", "=", self.env.company.id)], limit=1)
            if not journal or not journal.default_account_id:
                raise UserError(_("Hãy cấu hình nhật ký bán hàng và tài khoản doanh thu trước."))
            move = moves.create({
                "move_type": "out_invoice", "journal_id": journal.id, "partner_id": ticket.student_id.partner_id.id,
                "currency_id": self.env.ref("base.VND").id, "invoice_origin": ticket.name,
                "invoice_line_ids": [Command.create({
                    "name": _("Phí gửi xe %s", ticket.name), "quantity": 1,
                    "account_id": journal.default_account_id.id, "price_unit": ticket.fee,
                    "tax_ids": [Command.clear()],
                })],
            })
            ticket.invoice_id = move
        return {"type": "ir.actions.act_window", "res_model": "account.move", "view_mode": "form",
                "res_id": ticket.invoice_id.id}


class ParkingPayment(models.Model):
    _name = "parking.payment"
    _description = "Thanh toán gửi xe"
    _order = "paid_at desc, id desc"

    name = fields.Char(required=True, index=True, string="Mã giao dịch")
    ticket_id = fields.Many2one("parking.ticket", required=True, ondelete="restrict", index=True, string="Vé")
    plate = fields.Char(related="ticket_id.plate", store=True, index=True, string="Biển số")
    zone_id = fields.Many2one(related="ticket_id.zone_id", store=True, index=True, string="Khu vực")
    amount = fields.Integer(required=True, string="Số tiền (VNĐ)")
    method = fields.Selection(METHODS, required=True, string="Phương thức")
    paid_at = fields.Datetime(required=True, index=True, string="Ngày thanh toán")
    collected_by = fields.Many2one("res.users", required=True, ondelete="restrict", index=True, string="Nhân viên thu")
    state = fields.Selection([("success", "Thành công")], default="success", required=True, string="Trạng thái")
    _unique_ticket = models.Constraint("UNIQUE(ticket_id)", "Vé đã được thanh toán.")
    _unique_number = models.Constraint("UNIQUE(name)", "Mã giao dịch đã tồn tại.")
    _positive_amount = models.Constraint("CHECK(amount > 0)", "Số tiền phải lớn hơn 0.")
