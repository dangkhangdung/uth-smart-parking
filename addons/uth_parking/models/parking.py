import re
import unicodedata
from collections.abc import Collection
from string import ascii_lowercase, ascii_uppercase

from psycopg2.errors import UniqueViolation

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import SQL

METHODS = [("cash", "Tiền mặt"), ("transfer", "Chuyển khoản")]
STATES = [("parked", "Đang gửi"), ("done", "Đã trả xe"), ("cancelled", "Đã hủy")]
STAFF = "uth_parking.group_parking_staff"
ADMIN = "uth_parking.group_parking_admin"
PARKING_FEE = 5000
DATA_SOURCES = [("operation", "Vận hành"), ("demo", "Trình diễn"), ("unknown", "Chưa xác minh")]
PLATE_SEPARATORS = re.compile(r"[.\-\s]+")
PLATE_UPPERCASE = str.maketrans(ascii_lowercase + "đ", ascii_uppercase + "Đ")
PLATE_FORMAT = re.compile(
    r"([0-9]{2}) *(?:- *)?([A-Z][0-9A-Z]|M[ĐD][1-9]) *(?:- *)?([0-9]{2,3})\.?([0-9]{2})"
)


def plate_key(env, value):
    # Horizontal spacing and separators are allowed only at the usual component boundaries.
    match = None
    if isinstance(value, str) and len(value) <= 32:
        match = PLATE_FORMAT.fullmatch(value.strip(" ").translate(PLATE_UPPERCASE))
    if match and len(match[2]) == 3 and len(match[3]) != 3:
        match = None
    if not match:
        raise ValidationError(env._("Biển số xe máy không hợp lệ. Ví dụ: 59-A1 123.45 hoặc 59-MĐ1 123.45."))
    return "".join(match.groups()).replace("Đ", "D")


def _plate_search_key(value):
    if not isinstance(value, str):
        return value
    normalized = PLATE_SEPARATORS.sub("", value.translate(PLATE_UPPERCASE)).replace("Đ", "D")
    return normalized or value


def search_plate(_records, operator, value):
    # Odoo 19 reduces equality to in/not in before invoking the field callback.
    if operator in ("in", "not in") and isinstance(value, Collection) and not isinstance(value, (str, bytes)):
        value = [_plate_search_key(item) for item in value]
    elif operator in ("=", "!=", "like", "ilike", "=like", "=ilike", "not like", "not ilike"):
        value = _plate_search_key(value)
    return [("plate", operator, value)]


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
    # Retain the old schema for existing databases. This model has no parking ACL or UI.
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


class ParkingVehicle(models.Model):
    _name = "parking.vehicle"
    _description = "Xe máy"
    _rec_name = "plate"

    plate = fields.Char(required=True, index=True, search=search_plate, string="Biển số")
    student_id = fields.Many2one("parking.student", string="Chủ phương tiện (dữ liệu cũ)", ondelete="restrict",
                                 groups="base.group_no_one", copy=False, readonly=True)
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
        return super().create([{**v, "plate": plate_key(self.env, v.get("plate"))} for v in vals_list])

    def write(self, vals):
        if "plate" in vals or ("active" in vals and not vals["active"]):
            self.check_access("write")
            for vehicle in self.sorted("id"):
                serialize(vehicle)
                if vehicle.parked:
                    raise ValidationError(_("Không thể đổi biển số hoặc lưu trữ xe đang gửi."))
        if "plate" in vals:
            vals = {**vals, "plate": plate_key(self.env, vals["plate"])}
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

    @api.model
    def _normalize_values(self, vals):
        vals = dict(vals)
        for field, message in (
            ("code", _("Nhập mã khu vực hợp lệ.")),
            ("name", _("Nhập tên khu vực hợp lệ.")),
        ):
            if field in vals:
                value = vals[field]
                if (not isinstance(value, str) or not value.strip()
                        or any(unicodedata.category(char).startswith("C") for char in value)):
                    raise ValidationError(message)
                vals[field] = value.strip().upper() if field == "code" else value.strip()

        if "capacity" in vals:
            capacity = vals["capacity"]
            if isinstance(capacity, str) and re.fullmatch(r"[0-9]{1,10}", capacity.strip()):
                capacity = int(capacity)
            if type(capacity) is not int or not 1 <= capacity <= 2_147_483_647:
                raise ValidationError(_("Sức chứa phải là số nguyên dương không quá 2.147.483.647."))
            vals["capacity"] = capacity
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        missing = [field for field in ("code", "name", "capacity") if any(field not in vals for vals in vals_list)]
        defaults = self.default_get(missing) if missing else {}
        return super().create([self._normalize_values({**defaults, **vals}) for vals in vals_list])

    def write(self, vals):
        vals = self._normalize_values(vals)
        if {"capacity", "active"} & vals.keys():
            self.check_access("write")
            for zone in self.sorted("id"):
                serialize(zone)
                count = self.env["parking.ticket"].search_count([("zone_id", "=", zone.id), ("state", "=", "parked")])
                if vals.get("capacity", zone.capacity) < count:
                    raise ValidationError(_("Sức chứa mới thấp hơn số xe đang gửi."))
                if count and "active" in vals and not vals["active"]:
                    raise ValidationError(_("Khu vực vẫn còn xe đang gửi."))
        return super().write(vals)


class ParkingConfig(models.Model):
    _name = "parking.config"
    _description = "Cấu hình phí gửi xe"

    fee = fields.Integer(required=True, default=PARKING_FEE, string="Phí mỗi lượt (VNĐ)")
    _positive_fee = models.Constraint("CHECK(fee > 0)", "Phí gửi xe phải lớn hơn 0.")

    def _compute_display_name(self):
        for config in self:
            config.display_name = _("Phí gửi xe máy")

    @api.constrains("fee")
    def _check_fixed_fee(self):
        if any(config.fee != PARKING_FEE for config in self):
            raise ValidationError(_("Phí gửi xe cố định là 5.000 VNĐ/lượt."))


class ParkingOperator(models.Model):
    _name = "parking.operator"
    _description = "Nhân sự bãi xe"

    employee_id = fields.Many2one("hr.employee", required=True, ondelete="restrict", string="Nhân viên")
    name = fields.Char(compute="_compute_name", inverse="_inverse_name", store=True, string="Họ và tên")
    user_id = fields.Many2one(
        "res.users", ondelete="restrict", string="Tài khoản Odoo",
        domain=lambda self: self._parking_user_domain(),
    )
    login = fields.Char(related="user_id.login", string="Tên đăng nhập")
    account_status = fields.Selection([
        ("active", "Hoạt động"), ("locked", "Đã khóa"), ("unlinked", "Chưa liên kết"),
        ("ineligible", "Ngoài nhóm vận hành"),
    ], compute="_compute_account_status", compute_sudo=True, string="Đăng nhập")
    account_role = fields.Selection([("staff", "Bảo vệ"), ("admin", "Quản trị bãi xe")],
                                    compute="_compute_account_status", compute_sudo=True, string="Vai trò đăng nhập")
    employee_active = fields.Boolean(related="employee_id.active", string="Hồ sơ nhân sự đang dùng")
    active = fields.Boolean(default=True, string="Hồ sơ đang dùng")
    _unique_employee = models.Constraint("UNIQUE(employee_id)", "Nhân viên đã có trong danh sách bãi xe.")
    _unique_user = models.Constraint("UNIQUE(user_id)", "Tài khoản đã liên kết với nhân viên bãi xe.")

    @api.model
    def _parking_user_domain(self):
        protected_users = [self.env.ref(xmlid).id for xmlid in ("base.user_root", "base.user_admin")]
        technical_groups = [self.env.ref(xmlid).id for xmlid in ("base.group_system", "base.group_erp_manager")]
        return [
            ("id", "not in", protected_users),
            ("company_id", "=", self.env.user.company_id.id),
            ("all_group_ids", "in", [self.env.ref(STAFF).id]),
            ("all_group_ids", "not in", technical_groups),
        ]

    @api.constrains("user_id")
    def _check_parking_user(self):
        users = self.user_id
        if users:
            allowed = self.env["res.users"].sudo().with_context(active_test=False).search_count(
                [("id", "in", users.ids), *self._parking_user_domain()]
            )
            if allowed != len(users):
                raise ValidationError(_("Chỉ liên kết được tài khoản vận hành bãi xe của công ty hiện tại."))

    @api.depends("employee_id.name")
    def _compute_name(self):
        for operator in self:
            operator.name = operator.employee_id.sudo().name

    @api.depends("user_id", "user_id.active", "user_id.all_group_ids", "user_id.company_id", "employee_id.company_id")
    def _compute_account_status(self):
        staff = self.env.ref(STAFF)
        manager = self.env.ref(ADMIN)
        technical = self.env.ref("base.group_system") | self.env.ref("base.group_erp_manager")
        for operator in self:
            user = operator.user_id
            role = False
            if not user:
                status = "unlinked"
            elif (staff not in user.all_group_ids or user.all_group_ids & technical
                  or user.company_id != operator.employee_id.company_id):
                status = "ineligible"
            else:
                status = "active" if user.active else "locked"
                role = "admin" if manager in user.all_group_ids else "staff"
            operator.account_status = status
            operator.account_role = role

    @api.model
    def _ensure_guard_profile(self, user):
        operators = self.with_context({}, active_test=False).sudo().with_company(user.company_id)
        profile = operators.search([("user_id", "=", user.id)], limit=1)
        if not profile:
            profile = operators.create({"name": user.name, "user_id": user.id})
        return profile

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
                    "company_id": self.env.company.id,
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
    plate = fields.Char(required=True, readonly=True, index=True, search=search_plate, string="Biển số")
    vehicle_id = fields.Many2one("parking.vehicle", required=True, ondelete="restrict", index=True, string="Xe máy")
    student_id = fields.Many2one("parking.student", ondelete="restrict", index=True, string="Chủ phương tiện (dữ liệu cũ)",
                                 groups="base.group_no_one", copy=False, readonly=True)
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
    data_source = fields.Selection(DATA_SOURCES, required=True, default="unknown", readonly=True, copy=False,
                                   string="Nguồn dữ liệu")
    cancel_reason = fields.Text(string="Lý do hủy")
    cancelled_by = fields.Many2one("res.users", ondelete="restrict", string="Người hủy")
    cancelled_at = fields.Datetime(string="Thời điểm hủy")
    invoice_id = fields.Many2one("account.move", ondelete="restrict", string="Hóa đơn (dữ liệu cũ)",
                                 groups="base.group_no_one", copy=False, readonly=True)
    payment_ids = fields.One2many("parking.payment", "ticket_id", string="Giao dịch", groups=STAFF)
    revision = fields.Integer(copy=False)
    _unique_number = models.Constraint("UNIQUE(name)", "Mã vé bị trùng.")
    _active_vehicle = models.UniqueIndex("(vehicle_id) WHERE state = 'parked'", "Xe đã có vé đang gửi.")
    _positive_fee = models.Constraint("CHECK(fee > 0)", "Phí phải lớn hơn 0.")
    _done_details = models.Constraint(
        "CHECK(state <> 'done' OR (exit_at IS NOT NULL AND exit_at >= entry_at AND exit_by IS NOT NULL AND method IS NOT NULL))",
        "Vé hoàn tất cần có giờ ra, nhân viên và phương thức thanh toán.",
    )

    @api.depends("entry_at", "exit_at", "cancelled_at")
    def _compute_stay(self):
        now = fields.Datetime.now()
        for rec in self:
            end = rec.exit_at or rec.cancelled_at or now
            rec.stay_minutes = max(0, int((end - rec.entry_at).total_seconds() // 60)) if rec.entry_at else 0

    @api.model
    def _check_in(self, plate, zone_id, allow_create, note=None, *, brand=None, model_name=None):
        require_group(self.env)
        plate = plate_key(self.env, plate)
        zone = self.env["parking.zone"].browse(zone_id).exists()
        if not zone:
            raise UserError(_("Chọn khu vực giữ xe."))
        zone.check_access("read")
        serialize(zone)
        if not zone.active:
            raise UserError(_("Khu vực đã ngừng hoạt động."))
        vehicles = self.env["parking.vehicle"]
        vehicle = vehicles.with_context(active_test=False).search([("plate", "=", plate)], limit=1)
        if not vehicle and not allow_create:
            raise UserError(_("Chưa có biển số này. Chọn tạo nhanh xe máy để tiếp tục."))
        tickets = self.sudo()
        if vehicle:
            serialize(vehicle)
            if not vehicle.active:
                raise UserError(_("Xe đã lưu trữ. Hãy yêu cầu quản trị viên khôi phục hồ sơ xe."))
            active = tickets.search([("vehicle_id", "=", vehicle.id), ("state", "=", "parked")], limit=1)
            if active:
                raise UserError(_("Xe này đã có vé đang gửi %s tại %s.", active.name, active.zone_id.name))
        if tickets.search_count([("zone_id", "=", zone.id), ("state", "=", "parked")]) >= zone.capacity:
            raise UserError(_("Khu vực đã đầy. Hãy chọn khu vực khác."))
        with self.env.cr.savepoint():
            if not vehicle:
                try:
                    vehicle = vehicles.create({
                        "plate": plate, "brand": brand or False, "model_name": model_name or False,
                    })
                except UniqueViolation as error:
                    if error.diag.constraint_name != "parking_vehicle_unique_plate":
                        raise
                    raise UserError(_("Biển số vừa được nhân viên khác xử lý. Hãy kiểm tra lại vé đang gửi trước khi thử lại.")) from error
            return tickets._new_ticket(vehicle, zone, self.env.uid, fields.Datetime.now(), PARKING_FEE, note)

    @api.model
    def _new_ticket(self, vehicle, zone, user_id, entry, fee, note=None, *, source="operation"):
        return self.create({
            "name": self.env["ir.sequence"].next_by_code("parking.ticket"),
            "vehicle_id": vehicle.id, "plate": vehicle.plate,
            "zone_id": zone.id, "entry_at": entry, "entry_by": user_id, "fee": fee, "note": note,
            "data_source": source,
        })

    @api.model
    def _lookup_key(self, query):
        code = query.strip(" ").upper() if isinstance(query, str) and len(query) <= 32 else ""
        if re.fullmatch(r"UTH-[0-9]+", code):
            return "name", code
        return "plate", plate_key(self.env, query)

    @api.model
    def _find_parked(self, query):
        require_group(self.env)
        field, key = self._lookup_key(query)
        domain = [(field, "=", key)]
        ticket = self.search([("state", "=", "parked")] + domain, limit=1)
        if not ticket:
            paid = self.search([("state", "=", "done")] + domain, limit=1, order="exit_at desc, id desc")
            if paid:
                raise UserError(_("Không tìm thấy vé đang gửi. Vé %s đã hoàn tất thanh toán.", paid.name))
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
        with self.env.cr.savepoint():
            self.env["parking.payment"].create({
                "name": self.env["ir.sequence"].next_by_code("parking.payment"),
                "ticket_id": self.id, "amount": self.fee, "method": method,
                "paid_at": paid_at, "collected_by": user_id,
            })
            self.write({"state": "done", "method": method, "exit_at": paid_at, "exit_by": user_id})
            self.flush_recordset(["state"])

    def _cancel(self, reason):
        self.ensure_one()
        require_group(self.env)
        if not (reason or "").strip():
            raise ValidationError(_("Cần nhập lý do hủy vé."))
        ticket = self.sudo()
        serialize(ticket.zone_id)
        serialize(ticket)
        if ticket.state != "parked":
            raise UserError(_("Chỉ hủy được vé đang gửi."))
        ticket.write({"state": "cancelled", "cancel_reason": reason.strip(),
                      "cancelled_at": fields.Datetime.now(), "cancelled_by": self.env.uid})


class ParkingPayment(models.Model):
    _name = "parking.payment"
    _description = "Thanh toán gửi xe"
    _order = "paid_at desc, id desc"

    name = fields.Char(required=True, index=True, string="Mã giao dịch")
    ticket_id = fields.Many2one("parking.ticket", required=True, ondelete="restrict", index=True, string="Vé")
    plate = fields.Char(related="ticket_id.plate", store=True, index=True, search=search_plate, string="Biển số")
    zone_id = fields.Many2one(related="ticket_id.zone_id", store=True, index=True, string="Khu vực")
    data_source = fields.Selection(related="ticket_id.data_source", store=True, string="Nguồn dữ liệu")
    amount = fields.Integer(required=True, string="Số tiền (VNĐ)")
    method = fields.Selection(METHODS, required=True, string="Phương thức")
    paid_at = fields.Datetime(required=True, index=True, string="Ngày thanh toán")
    collected_by = fields.Many2one("res.users", required=True, ondelete="restrict", index=True, string="Nhân viên thu")
    state = fields.Selection([("success", "Thành công")], default="success", required=True, string="Trạng thái")
    _unique_ticket = models.Constraint("UNIQUE(ticket_id)", "Vé đã được thanh toán.")
    _unique_number = models.Constraint("UNIQUE(name)", "Mã giao dịch đã tồn tại.")
    _positive_amount = models.Constraint("CHECK(amount > 0)", "Số tiền phải lớn hơn 0.")
