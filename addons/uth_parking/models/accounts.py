import re
from secrets import token_hex, token_urlsafe

from odoo import Command, _, api, fields, models
from odoo.exceptions import AccessDenied, AccessError, UserError, ValidationError

from .parking import ADMIN, STAFF, require_group

INITIAL_GUARD_LOGINS = frozenset(f"baove{number:02}" for number in range(1, 6))


class ParkingAccountEvent(models.Model):
    _name = "parking.account.event"
    _description = "Nhật ký quản lý tài khoản bãi xe"
    _order = "id desc"

    company_id = fields.Many2one("res.company", required=True, index=True, string="Công ty")
    actor_id = fields.Many2one("res.users", readonly=True, string="Người thực hiện")
    target_login = fields.Char(required=True, index=True, string="Tài khoản")
    operation = fields.Selection([
        ("create", "Tạo tài khoản"), ("edit", "Chỉnh sửa"), ("reset", "Đặt lại mật khẩu"),
        ("lock", "Khóa tài khoản"), ("unlock", "Mở khóa tài khoản"), ("own", "Đổi mật khẩu cá nhân"),
    ], required=True, string="Thao tác")
    detail = fields.Char(string="Nội dung")

    @api.model
    def _record_event(self, user, operation, detail=None):
        self.with_context({}).sudo().create({
            "company_id": user.company_id.id,
            "actor_id": self.env.uid,
            "target_login": user.login,
            "operation": operation,
            "detail": detail,
        })


class ParkingAccount(models.AbstractModel):
    _name = "parking.account"
    _description = "Quản lý tài khoản bãi xe"

    @api.model
    def _users(self):
        return self.env["res.users"].with_context({}, active_test=False, no_reset_password=True).sudo()

    @api.model
    def _can_manage(self, user):
        staff = self.env.ref(STAFF).sudo()
        protected = self.env.ref("base.user_admin").id
        return (
            user.id not in (self.env.uid, protected)
            and user.company_id == self.env.user.company_id
            and staff in user.all_group_ids
            and user.all_group_ids <= staff.all_implied_ids
        )

    @api.model
    def _target(self, user_id):
        if type(user_id) is not int or user_id <= 0:
            raise ValidationError(_("Tài khoản không hợp lệ."))
        user = self._users().browse(user_id).exists()
        if not user or not self._can_manage(user):
            raise AccessError(_("Chỉ có thể quản lý tài khoản bảo vệ của công ty hiện tại."))
        user.lock_for_update()
        return user

    @api.model
    def accounts(self, query="", role="all", status="all", page=0):
        require_group(self.env, ADMIN)
        if (not isinstance(query, str) or len(query) > 120 or role not in ("all", "admin", "staff")
                or status not in ("all", "active", "locked") or type(page) is not int or not 0 <= page <= 10000):
            raise ValidationError(_("Bộ lọc tài khoản không hợp lệ."))
        staff_id, admin_id = self.env.ref(STAFF).id, self.env.ref(ADMIN).id
        domain = [("company_id", "=", self.env.user.company_id.id), ("all_group_ids", "in", [staff_id])]
        if role != "all":
            domain.append(("all_group_ids", "in" if role == "admin" else "not in", [admin_id]))
        if status != "all":
            domain.append(("active", "=", status == "active"))
        if query.strip():
            domain += ["|", ("name", "ilike", query.strip()), ("login", "ilike", query.strip())]
        users = self._users()
        limit = 25
        total = users.search_count(domain)
        page = min(page, max(0, (total - 1) // limit))
        rows = users.search_fetch(domain, ["name", "login", "active", "create_date", "company_id"],
                                  offset=page * limit, limit=limit, order="login, id")
        profiles = self.env["parking.operator"].sudo().with_context(active_test=False).search_fetch(
            [("user_id", "in", rows.ids)], ["user_id", "active", "employee_id"],
        )
        profile_by_user = {
            profile.user_id.id: "active" if profile.active and profile.employee_active else "archived"
            for profile in profiles
        }
        return {
            "total": total, "page": page, "limit": limit,
            "rows": [{
                "id": user.id,
                "name": user.name,
                "login": user.login,
                "role": "admin" if admin_id in user.all_group_ids.ids else "staff",
                "active": user.active,
                "created": user.create_date,
                "manageable": self._can_manage(user),
                "initial_roster": user.login in INITIAL_GUARD_LOGINS,
                "profile_status": profile_by_user.get(user.id, "unlinked"),
            } for user in rows],
        }

    @api.model
    def _identity_values(self, name, login):
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120:
            raise ValidationError(_("Nhập họ và tên từ 1 đến 120 ký tự."))
        if not isinstance(login, str) or not re.fullmatch(r"[a-z0-9][a-z0-9._@+-]{2,79}", login.strip().lower()):
            raise ValidationError(_("Tên đăng nhập cần có từ 3 đến 80 ký tự hợp lệ và không chứa khoảng trắng."))
        return {"name": name.strip(), "login": login.strip().lower()}

    @api.model
    def create_guard(self, name, login):
        require_group(self.env, ADMIN)
        vals = self._identity_values(name, login)
        users = self._users()
        if users.search_count([("login", "=", vals["login"])], limit=1):
            raise ValidationError(_("Tên đăng nhập đã được sử dụng."))
        password = token_urlsafe(18)
        company = self.env.user.company_id
        user = users.create({
            **vals, "password": password, "lang": self.env.user.lang or "en_US",
            "tz": "Asia/Ho_Chi_Minh", "company_id": company.id,
            "company_ids": [Command.set(company.ids)], "group_ids": [Command.set([self.env.ref(STAFF).id])],
        })
        self.env["parking.operator"]._ensure_guard_profile(user)
        self.env["parking.account.event"]._record_event(user, "create")
        return {"id": user.id, "login": user.login, "password": password}

    @api.model
    def update_guard(self, user_id, name, login):
        require_group(self.env, ADMIN)
        user = self._target(user_id)
        vals = self._identity_values(name, login)
        if self._users().search_count([("login", "=", vals["login"]), ("id", "!=", user.id)], limit=1):
            raise ValidationError(_("Tên đăng nhập đã được sử dụng."))
        if vals != {"name": user.name, "login": user.login}:
            previous = f"{user.name} ({user.login})"
            previous_name = user.name
            user.write(vals)
            profile = self.env["parking.operator"]._ensure_guard_profile(user)
            if profile.name == previous_name and profile.name != user.name:
                profile.name = user.name
            detail = f"{previous} → {user.name} ({user.login})"
            self.env["parking.account.event"]._record_event(user, "edit", detail)
        return True

    @api.model
    def reset_guard_password(self, user_id):
        require_group(self.env, ADMIN)
        user = self._target(user_id)
        password = token_urlsafe(18)
        user.write({"password": password})
        self.env["parking.account.event"]._record_event(user, "reset")
        return {"login": user.login, "password": password}

    @api.model
    def set_guard_active(self, user_id, active):
        require_group(self.env, ADMIN)
        if type(active) is not bool:
            raise ValidationError(_("Trạng thái tài khoản không hợp lệ."))
        user = self._target(user_id)
        if user.active != active:
            # The nonce invalidates old sessions even if active changes back before their next request.
            user.write({"active": active, "parking_session_nonce": token_hex(16)})
            self.env["parking.account.event"]._record_event(user, "unlock" if active else "lock")
        return True

    @api.model
    def change_own_password(self, current, password):
        require_group(self.env)
        if not isinstance(current, str) or not current or len(current) > 4096:
            raise ValidationError(_("Nhập mật khẩu hiện tại."))
        if (not isinstance(password, str) or not 12 <= len(password) <= 128
                or password != password.strip() or password == current):
            raise ValidationError(_("Mật khẩu mới phải khác mật khẩu hiện tại và có từ 12 đến 128 ký tự."))
        try:
            self.env["res.users"].change_password(current, password)
        except AccessDenied as exc:
            raise UserError(_("Mật khẩu hiện tại không đúng.")) from exc
        self.env["parking.account.event"]._record_event(self.env.user, "own")
        return True


class ResUsers(models.Model):
    _inherit = "res.users"

    parking_session_nonce = fields.Char(copy=False, groups="base.group_system")

    def _get_session_token_fields(self):
        return super()._get_session_token_fields() | {"parking_session_nonce"}

    def preference_change_password(self):
        if self.env.user.has_group(STAFF):
            return self.env.ref("uth_parking.action_personal_password").sudo()._get_action_dict()
        return super().preference_change_password()
