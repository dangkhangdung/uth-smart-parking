{
    "name": "UTH Smart Parking",
    "author": "UTH Smart Parking contributors",
    "summary": "Quản lý gửi xe máy trong khuôn viên trường",
    "version": "19.0.1.0.0",
    "category": "Operations",
    "license": "LGPL-3",
    "depends": ["web", "contacts", "hr", "account"],
    "data": [
        "security/groups.xml",
        "security/ir.model.access.csv",
        "data/parking.xml",
        "views/wizards.xml",
        "views/models.xml",
        "report/ticket.xml",
        "views/menus.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "uth_parking/static/src/dashboard.js",
            "uth_parking/static/src/dashboard.xml",
            "uth_parking/static/src/dashboard.scss",
        ],
    },
    "application": True,
}
