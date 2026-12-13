from odoo import api, models

from .parking import STAFF


class ParkingUsers(models.Model):
    _inherit = "res.users"

    def _init_odoobot(self):
        self.ensure_one()
        if self.has_group(STAFF) and not self.has_group("base.group_system"):
            # OdooBot onboarding requires access to Discuss during web client startup.
            return self.env["discuss.channel"]
        return super()._init_odoobot()


class ParkingMenus(models.Model):
    _inherit = "ir.ui.menu"

    @api.model
    def _parking_roots(self):
        if not self.env.user.has_group(STAFF):
            return None
        roots = self.env.ref("uth_parking.parking_root", raise_if_not_found=False)
        if not roots:
            return None
        if self.env.user.has_group("base.group_system"):
            roots |= self.env.ref("base.menu_administration")
        return roots.ids

    @api.model
    def _load_menus_blacklist(self):
        hidden = super()._load_menus_blacklist()
        roots = self._parking_roots()
        if roots:
            hidden = list(set(hidden) | set(self.sudo().search([
                ("parent_id", "=", False), ("id", "not in", roots),
            ]).ids))
        return hidden

    @api.model
    def get_user_roots(self):
        menus = super().get_user_roots()
        roots = self._parking_roots()
        return menus.filtered(lambda menu: menu.id in roots) if roots else menus


class ParkingSession(models.AbstractModel):
    _inherit = "ir.http"

    def session_info(self):
        info = super().session_info()
        user = self.env.user
        if user.has_group(STAFF):
            dashboard = self.env.ref("uth_parking.action_dashboard")
            info["home_action_id"] = dashboard.id
            info["registry_hash"] = f"{info['registry_hash']}-uth-{user.id}"
            info["uth_parking"] = {
                "technical": user.has_group("base.group_system"),
                "account_admin": user.has_group("uth_parking.group_parking_admin"),
                "home": dashboard.id,
                "settings": self.env.ref("base_setup.action_general_configuration").id,
                "logo": bool(user.company_id.logo_web and not user.company_id.uses_default_logo),
                "aliases": {
                    str(self.env.ref("uth_parking." + action).id): menu
                    for action, menu in [
                        ("action_ticket_report", "menu_counts"),
                        ("action_payment_report", "menu_revenue"),
                        ("action_account_events", "menu_accounts"),
                    ]
                },
            }
        return info
