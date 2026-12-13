from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from odoo import _, api, models
from odoo.exceptions import ValidationError

from .parking import require_group

LOCAL = ZoneInfo("Asia/Ho_Chi_Minh")
UTC = ZoneInfo("UTC")


def bounds(field, start, stop):
    def utc(day):
        return datetime.combine(day, time.min, tzinfo=LOCAL).astimezone(UTC).replace(tzinfo=None)
    return [(field, ">=", utc(start)), (field, "<", utc(stop))]


def totals_by_period(records, domain, field, interval, aggregate):
    rows = records.with_context(tz=LOCAL.key)._read_group(domain, [f"{field}:{interval}"], [aggregate])
    return {period.date(): total or 0 for period, total in rows}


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
        last_week = today - timedelta(days=6)
        months = [month - relativedelta(months=i) for i in reversed(range(12))]
        entered = totals_by_period(self, bounds("entry_at", last_week, tomorrow), "entry_at", "day", "__count")
        exited = totals_by_period(
            self, bounds("exit_at", last_week, tomorrow) + [("state", "=", "done")], "exit_at", "day", "__count"
        )
        zones = self.env["parking.zone"].with_context(active_test=False).search_read(
            [], ["name", "active", "capacity", "parked_count", "free_count", "usage"]
        )
        active = [zone for zone in zones if zone["active"]]
        capacity = sum(zone["capacity"] for zone in active)
        occupied = sum(zone["parked_count"] for zone in active)
        result = {
            "capacity": capacity, "occupied": occupied, "free": capacity - occupied,
            "usage": round(occupied * 100 / capacity, 1) if capacity else 0,
            "today_in": entered.get(today, 0),
            "today_out": exited.get(today, 0),
            "zones": zones,
            "recent": self.search_read(bounds("entry_at", start, tomorrow),
                                       ["name", "plate", "zone_id", "entry_at", "state"], limit=8),
            "daily": [], "monthly": [], "finance": True,
        }
        payment = self.env["parking.payment"]
        successful = [("state", "=", "success")]
        daily_revenue = totals_by_period(
            payment, successful + bounds("paid_at", last_week, tomorrow), "paid_at", "day", "amount:sum"
        )
        monthly_revenue = totals_by_period(
            payment, successful + bounds("paid_at", months[0], tomorrow), "paid_at", "month", "amount:sum"
        )
        result.update({
            "revenue_today": daily_revenue.get(today, 0),
            "revenue_month": monthly_revenue.get(month, 0),
            "monthly": [
                {"label": period.strftime("%m/%Y"), "revenue": monthly_revenue.get(period, 0)} for period in months
            ],
            "recent_payments": payment.search_read(
                successful + bounds("paid_at", start, tomorrow),
                ["name", "plate", "ticket_id", "amount", "method", "paid_at"], limit=8
            ),
        })
        for offset in range(7):
            day = last_week + timedelta(days=offset)
            result["daily"].append({
                "label": day.strftime("%d/%m"), "entered": entered.get(day, 0),
                "exited": exited.get(day, 0), "revenue": daily_revenue.get(day, 0),
            })
        return result
