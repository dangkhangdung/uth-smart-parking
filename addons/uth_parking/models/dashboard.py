from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from dateutil.relativedelta import relativedelta

from .parking import ADMIN, require_group

LOCAL = ZoneInfo("Asia/Ho_Chi_Minh")
UTC = ZoneInfo("UTC")


def bounds(field, start, stop):
    def utc(day):
        return datetime.combine(day, time.min, tzinfo=LOCAL).astimezone(UTC).replace(tzinfo=None)
    return [(field, ">=", utc(start)), (field, "<", utc(stop))]


class ParkingDashboard(models.Model):
    _inherit = "parking.ticket"

    @api.model
    def dashboard_data(self, days=30):
        require_group(self.env)
        if type(days) is not int or days not in (7, 30, 90):
            raise ValidationError(_("Khoảng thời gian không hợp lệ."))
        today = datetime.now(LOCAL).date()
        month = today.replace(day=1)
        tomorrow = today + timedelta(days=1)
        start = today - timedelta(days=days - 1)
        zones = self.env["parking.zone"].with_context(active_test=False).search_read(
            [], ["name", "active", "capacity", "parked_count", "free_count", "usage"]
        )
        active = [zone for zone in zones if zone["active"]]
        capacity = sum(zone["capacity"] for zone in active)
        occupied = sum(zone["parked_count"] for zone in active)
        result = {
            "capacity": capacity, "occupied": occupied, "free": capacity - occupied,
            "usage": round(occupied * 100 / capacity, 1) if capacity else 0,
            "today_in": self.search_count(bounds("entry_at", today, tomorrow)),
            "today_out": self.search_count(bounds("exit_at", today, tomorrow) + [("state", "=", "done")]),
            "zones": zones,
            "recent": self.search_read(bounds("entry_at", start, tomorrow),
                                       ["name", "plate", "zone_id", "entry_at", "state"], limit=8),
            "daily": [], "monthly": [], "finance": self.env.user.has_group(ADMIN),
        }
        if result["finance"]:
            payment = self.env["parking.payment"]

            def revenue(first, last):
                return payment._read_group(
                    bounds("paid_at", first, last) + [("state", "=", "success")], [], ["amount:sum"]
                )[0][0] or 0

            result.update({"students": self.env["parking.student"].with_context(active_test=False).search_count([]),
                           "revenue_today": revenue(today, tomorrow),
                           "revenue_month": revenue(month, month + relativedelta(months=1))})
            for i in reversed(range(12)):
                first = month - relativedelta(months=i)
                result["monthly"].append({"label": first.strftime("%m/%Y"), "revenue": revenue(first, first + relativedelta(months=1))})
        for i in reversed(range(7)):
            first = today - timedelta(days=i)
            last = first + timedelta(days=1)
            row = {"label": first.strftime("%d/%m"), "entered": self.search_count(bounds("entry_at", first, last)),
                   "exited": self.search_count(bounds("exit_at", first, last) + [("state", "=", "done")])}
            if result["finance"]:
                row["revenue"] = revenue(first, last)
            result["daily"].append(row)
        return result
