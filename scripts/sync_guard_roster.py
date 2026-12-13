"""Run in Odoo shell after provisioning the five guard accounts."""
accounts = env["parking.account"]
operators = env["parking.operator"].with_context(active_test=False)
logins = [f"baove{number:02}" for number in range(1, 6)]
guards = accounts._users().search([("login", "in", logins)], order="login")
if guards.mapped("login") != logins:
    raise RuntimeError("Provision all five guard accounts before syncing the roster.")

staff_group = env.ref("uth_parking.group_parking_staff")
for guard in guards:
    if staff_group not in guard.all_group_ids or not guard.all_group_ids <= staff_group.all_implied_ids:
        raise RuntimeError(f"{guard.login} does not have the expected guard role.")
    operators._ensure_guard_profile(guard)

for number, login in enumerate(["parking.manager", "parking.staff", False, False, False], 1):
    candidates = operators.search([("name", "=", f"Nhân viên Demo {number}"), ("active", "=", True)])
    candidates.filtered(lambda profile: profile.user_id.login == login).write({"active": False})

env.cr.commit()
print("Parking roster linked: " + ", ".join(logins), flush=True)
