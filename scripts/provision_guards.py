"""Run with Odoo shell. Only newly created passwords are printed to stdout."""
import json

from odoo import Command

admin_group = env.ref("uth_parking.group_parking_admin")
admin = env["res.users"].with_context(active_test=False).search([("login", "=", "admin")], limit=1)
if not admin or not admin.active:
    raise RuntimeError("The existing active admin account is required.")
if admin_group not in admin.all_group_ids:
    admin.write({"group_ids": [Command.link(admin_group.id)]})

accounts = env["parking.account"].with_user(admin)
credentials = []
for number in range(1, 6):
    login = f"baove{number:02}"
    existing = accounts._users().search([("login", "=", login)], limit=1)
    if existing:
        if not accounts._can_manage(existing):
            raise RuntimeError(f"Existing {login} is outside the expected parking role.")
        continue
    credentials.append(accounts.create_guard(f"Bảo vệ {number:02}", login))

env.cr.commit()
print("PARKING_NEW_CREDENTIALS " + json.dumps(credentials), flush=True)
