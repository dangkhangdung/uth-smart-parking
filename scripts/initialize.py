import os
from odoo import Command

env.ref("base.lang_vi_VN").write({"date_format": "%d/%m/%Y"})
params = env["ir.config_parameter"]
if not params.get_param("uth_parking.bootstrap_done"):
    env.ref("base.user_admin").write({
        "password": os.environ["PARKING_ADMIN_PASSWORD"],
        "lang": "vi_VN", "tz": "Asia/Ho_Chi_Minh",
        "group_ids": [Command.link(env.ref("uth_parking.group_parking_admin").id)],
    })
    params.set_param("uth_parking.bootstrap_done", "1")
if os.environ.get("PARKING_SEED_DEMO") == "1":
    demo_password = os.environ.get("PARKING_DEMO_PASSWORD")
    if not demo_password:
        raise ValueError("Đặt PARKING_DEMO_PASSWORD trước khi bật PARKING_SEED_DEMO=1.")
    env["parking.ticket"]._seed_demo(demo_password)
env.cr.commit()
