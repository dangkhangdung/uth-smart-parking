"""Execute inside Odoo shell on the empty uth_parking_v2_batch database."""
from datetime import datetime, time, timedelta, timezone
from time import perf_counter
from unittest.mock import patch
from zoneinfo import ZoneInfo

from odoo import Command, fields
from odoo.tools import SQL


def create_user(env, login, role):
    return env["res.users"].create({
        "name": login,
        "login": login,
        "tz": "Asia/Ho_Chi_Minh",
        "group_ids": [Command.set([env.ref(f"uth_parking.group_parking_{role}").id])],
    })


def verify_batch(env, manager, entries, exits):
    ticket = env["parking.ticket"].with_user(manager)
    payment = env["parking.payment"].with_user(manager).with_context(tz="Asia/Ho_Chi_Minh")
    expected_total = exits * 5000
    env.flush_all()
    env.cr.execute("""
        SELECT count(*), count(*) FILTER (WHERE state='parked'),
               count(*) FILTER (WHERE state='done'), count(DISTINCT name)
        FROM parking_ticket
    """)
    assert env.cr.fetchone() == (entries, entries - exits, exits, entries)
    env.cr.execute("""
        SELECT count(*), count(DISTINCT ticket_id), sum(amount),
               count(*) FILTER (WHERE amount <> 5000 OR state <> 'success')
        FROM parking_payment
    """)
    assert env.cr.fetchone() == (exits, exits, expected_total, 0)
    env.cr.execute("""
        SELECT count(*) FROM parking_ticket t
        LEFT JOIN parking_payment p ON p.ticket_id=t.id
        WHERE (t.state='done') IS DISTINCT FROM (p.id IS NOT NULL)
           OR (p.id IS NOT NULL AND (p.amount,p.paid_at,p.method,p.collected_by)
                IS DISTINCT FROM (t.fee,t.exit_at,t.method,t.exit_by))
    """)
    assert env.cr.fetchone() == (0,)
    report = ticket.dashboard_data()
    assert (report["today_in"], report["today_out"], report["occupied"]) == (entries, exits, entries - exits)
    assert report["free"] == report["capacity"] - entries + exits
    assert report["revenue_today"] == report["revenue_month"] == expected_total
    assert (report["daily"][-1]["entered"], report["daily"][-1]["exited"]) == (entries, exits)
    assert report["monthly"][-1]["revenue"] == expected_total
    history = payment.search_read([], ["amount", "ticket_id"], limit=80)
    assert len(history) == min(exits, 80) and all(row["amount"] == 5000 for row in history)
    assert report["recent_payments"][0]["id"] == history[0]["id"]
    for interval in ("day", "month", "year"):
        groups = payment._read_group([("state", "=", "success")], [f"paid_at:{interval}"], ["amount:sum"])
        env.cr.execute(SQL("""
            SELECT date_trunc(%s, (paid_at AT TIME ZONE 'UTC') AT TIME ZONE 'Asia/Ho_Chi_Minh'), sum(amount)
            FROM parking_payment WHERE state='success' GROUP BY 1
        """, interval))
        assert dict(groups) == dict(env.cr.fetchall())
    print(f"PASS volume: in={entries} out={exits} parked={entries - exits} revenue={expected_total}", flush=True)


def run(env):
    assert env.cr.dbname == "uth_parking_v2_batch" and not env["parking.ticket"].search_count([])
    manager = create_user(env, "qa.v2.batch.manager", "admin")
    staff = create_user(env, "qa.v2.batch.staff", "staff")
    entry = env["parking.gate.in"].with_user(staff)
    exit_wizard = env["parking.gate.out"].with_user(staff)
    tickets = env["parking.ticket"].with_user(staff)
    zones = [env.ref(f"uth_parking.zone_{code}") for code in "abc"]
    start = perf_counter()
    previous_in = previous_out = 0
    local = ZoneInfo("Asia/Ho_Chi_Minh")
    today = datetime.now(local).date()

    def clock(day, value):
        return datetime.combine(day, value, tzinfo=local).astimezone(timezone.utc).replace(tzinfo=None)

    def leave(query, method):
        wizard = exit_wizard.create({"query": query})
        wizard.action_find()
        wizard.write({"method": method, "received": True})
        wizard.action_confirm()
        return wizard.ticket_id

    with patch.object(fields.Datetime, "now", return_value=clock(today, time(12, 0, 10))):
        for target_in, target_out in ((100, 70), (500, 350), (1000, 700)):
            for i in range(previous_in, target_in):
                entry.create({"plate": f"85-Q1 {i:05d}", "zone_id": zones[i % 3].id}).action_confirm()
            for i in range(previous_out, target_out):
                plate = f"85-q1 {i:05d}"
                query = tickets._find_parked(plate).name if i % 2 else plate
                ticket = leave(query, "transfer" if i % 2 else "cash")
                assert ticket.exit_at == ticket.entry_at and ticket.stay_minutes == 0
            verify_batch(env, manager, target_in, target_out)
            previous_in, previous_out = target_in, target_out

    plate = "85Q199999"
    with patch.object(fields.Datetime, "now", return_value=clock(today - timedelta(days=1), time(23, 59))):
        entry.create({"plate": plate, "zone_id": zones[0].id}).action_confirm()
    with patch.object(fields.Datetime, "now", return_value=clock(today, time(0, 1))):
        overnight = leave(plate, "cash")
    assert overnight.stay_minutes == 2 and overnight.state == "done"
    before = tickets.with_user(manager).dashboard_data()
    assert before["today_in"] == 1000 and before["today_out"] == 701
    assert before["revenue_today"] == 3505000
    assert before["daily"][-2]["entered"] == 1
    assert before["daily"][-2]["exited"] == 0
    assert before["occupied"] == 300
    print(f"PASS midnight and same-minute visits, {perf_counter() - start:.1f}s total", flush=True)


try:
    run(env)
finally:
    env.cr.rollback()
