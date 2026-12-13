"""Normalize this instance after taking a backup. Run with Odoo shell."""
from secrets import token_hex

company = env.ref("base.main_company")
users = env["res.users"].with_context(active_test=False)
required = ["admin"] + [f"baove{number:02}" for number in range(1, 6)]
active = users.search([("login", "in", required), ("active", "=", True)])
if set(active.mapped("login")) != set(required):
    raise RuntimeError("The six active parking accounts must exist before switching the workspace.")

if company.name == "My Company":
    company.name = "UTH Smart Parking"

demo_accounts = {
    "parking.manager": "Quản lý Demo",
    "parking.staff": "Bảo vệ Demo",
}
for login, name in demo_accounts.items():
    demo_user = users.search([
        ("login", "=", login), ("active", "=", True), ("name", "=", name), ("company_id", "=", company.id),
    ], limit=1)
    if demo_user:
        demo_user.write({"active": False, "parking_session_nonce": token_hex(16)})

profiles = env["parking.operator"].with_context(active_test=False)
for number, login in enumerate(["parking.manager", "parking.staff", False, False, False], 1):
    demo_profiles = profiles.search([
        ("name", "=", f"Nhân viên Demo {number}"), ("employee_id.company_id", "=", company.id),
    ]).filtered(lambda profile: profile.user_id.login == login)
    demo_profiles.filtered("active").write({"active": False})
    demo_profiles.employee_id.filtered(lambda employee: employee.active and not employee.user_id).write({"active": False})

students = env["parking.student"].with_context(active_test=False).search([("code", "=like", "DEMO%")])
demo_contacts = students.filtered(
    lambda student: len(student.code) == 7 and student.code[4:].isdigit()
    and student.name == f"Sinh viên Demo {student.code[4:]}"
    and student.email == f"sv{student.code[4:]}@example.invalid"
    and not student.partner_id.user_ids
).partner_id
demo_contacts.filtered("active").write({"active": False})

env.cr.commit()
print(f"UTH workspace ready. Verified {len(active)} active accounts and {len(demo_contacts)} sample contacts.", flush=True)
