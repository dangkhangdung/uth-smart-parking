from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from odoo import api, models
from odoo.exceptions import ValidationError

from .dashboard import LOCAL, bounds, source_domain
from .parking import STATES, require_group


def report_period(env, date_field, period):
    today = datetime.now(LOCAL).date()
    tomorrow = today + timedelta(days=1)
    month = today.replace(day=1)
    ranges = {
        "today": (today, tomorrow),
        "week": (today - timedelta(days=6), tomorrow),
        "recent_30": (today - timedelta(days=29), tomorrow),
        "recent_90": (today - timedelta(days=89), tomorrow),
        "month": (month, tomorrow),
        "previous_month": (month - relativedelta(months=1), month),
    }
    if period == "all":
        return [], "Toàn bộ thời gian", "month"
    if not isinstance(period, str) or period not in ranges:
        raise ValidationError(env._("Khoảng thời gian không hợp lệ."))

    start, stop = ranges[period]
    last_day = stop - timedelta(days=1)
    label = start.strftime("%d/%m/%Y")
    if start != last_day:
        label += " – " + last_day.strftime("%d/%m/%Y")
    return bounds(date_field, start, stop), label, "day"


def report_action(env, action_name, domain, source_label, period_label):
    action = env.ref(action_name)._get_action_dict()
    name = f"{action['name']} · {source_label} · {period_label}"
    return {**action, "name": name, "display_name": name, "domain": domain, "context": {"tz": LOCAL.key}}


class ParkingRevenue(models.Model):
    _inherit = "parking.payment"

    @api.model
    def revenue_summary(self, period="month", source="operation"):
        require_group(self.env)
        scope, source_label = source_domain(self.env, source)
        domain, label, interval = report_period(self.env, "paid_at", period)
        domain += scope + [("state", "=", "success")]
        groups = self.with_context(tz=LOCAL.key)._read_group(
            domain, [f"paid_at:{interval}", "method"], ["amount:sum", "__count"]
        )
        totals = {"cash": 0, "transfer": 0, "total": 0, "count": 0}
        rows = {}
        date_format = "%m/%Y" if interval == "month" else "%d/%m/%Y"
        for paid_at, method, amount, count in groups:
            row = rows.setdefault(paid_at, {**dict.fromkeys(totals, 0), "label": paid_at.strftime(date_format)})
            for result in (row, totals):
                result[method] += amount
                result["total"] += amount
                result["count"] += count
        return {
            "label": label,
            "source_label": source_label,
            "interval": interval,
            "totals": totals,
            "rows": [rows[key] for key in sorted(rows, reverse=True)],
        }

    @api.model
    def open_revenue_details(self, period, advanced=False, source="operation"):
        require_group(self.env)
        scope, source_label = source_domain(self.env, source)
        domain, period_label, _interval = report_period(self.env, "paid_at", period)
        domain += scope + [("state", "=", "success")]
        action_name = "uth_parking.action_payment_report" if advanced else "uth_parking.action_payment"
        return report_action(self.env, action_name, domain, source_label, period_label)


class ParkingVisits(models.Model):
    _inherit = "parking.ticket"

    @api.model
    def visits_summary(self, period="month", source="operation"):
        require_group(self.env)
        scope, source_label = source_domain(self.env, source)
        domain, label, interval = report_period(self.env, "entry_at", period)
        groups = self.with_context(tz=LOCAL.key)._read_group(
            domain + scope, [f"entry_at:{interval}", "state"], ["__count"]
        )
        empty_counts = {"total": 0, **{state: 0 for state, _label in STATES}}
        totals = empty_counts.copy()
        rows = {}
        date_format = "%m/%Y" if interval == "month" else "%d/%m/%Y"
        for entry_at, state, count in groups:
            row = rows.setdefault(entry_at, {**empty_counts, "label": entry_at.strftime(date_format)})
            for result in (row, totals):
                result[state] += count
                result["total"] += count
        return {
            "label": label,
            "source_label": source_label,
            "interval": interval,
            "totals": totals,
            "rows": [rows[key] for key in sorted(rows, reverse=True)],
        }

    @api.model
    def open_visits_details(self, period, advanced=False, source="operation"):
        require_group(self.env)
        scope, source_label = source_domain(self.env, source)
        domain, period_label, _interval = report_period(self.env, "entry_at", period)
        action_name = "uth_parking.action_ticket_report" if advanced else "uth_parking.action_ticket"
        return report_action(self.env, action_name, domain + scope, source_label, period_label)
