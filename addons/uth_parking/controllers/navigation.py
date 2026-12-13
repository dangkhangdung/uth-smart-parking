from odoo import _, http
from odoo.addons.web.controllers.action import Action
from odoo.addons.web.controllers.home import Home
from odoo.exceptions import AccessError
from odoo.http import request

from ..models.parking import ADMIN, STAFF


class ParkingHome(Home):
    def _login_redirect(self, uid, redirect=None):
        destination = super()._login_redirect(uid, redirect=redirect)
        if (destination in ("/odoo", "/web", "/odoo?") and request.session.uid == uid
                and request.env["res.users"].sudo().browse(uid).has_group(STAFF)):
            dashboard = request.env.ref("uth_parking.action_dashboard")
            return f"/odoo/action-{dashboard.id}"
        return destination


class ParkingActions(Action):
    @http.route()
    def load(self, action_id, context=None):
        result = super().load(action_id, context=context)
        user = request.env.user
        if result and user.has_group(STAFF) and not user.has_group("base.group_system"):
            menus = request.env["ir.ui.menu"].load_menus(False)
            visible = {menu.get("action_id") for menu in menus.values()}
            extras = ["action_gate_cancel", "action_ticket_report", "action_payment_report", "action_ticket_print"]
            if user.has_group(ADMIN):
                extras.append("action_account_events")
            visible.update(request.env.ref("uth_parking." + name).id for name in extras)
            if result.get("id") not in visible:
                raise AccessError(_("Màn hình này không thuộc quyền vận hành bãi xe."))
        return result

    @http.route()
    def run(self, action_id, context=None):
        user = request.env.user
        if user.has_group(STAFF) and not user.has_group("base.group_system"):
            raise AccessError(_("Thao tác quản trị này yêu cầu quyền quản trị hệ thống."))
        return super().run(action_id, context=context)
