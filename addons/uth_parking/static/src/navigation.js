/** @odoo-module **/
import { Component, useState, onMounted, useExternalListener } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { user } from "@web/core/user";
import { patch } from "@web/core/utils/patch";
import { useBus, useService } from "@web/core/utils/hooks";
import { WebClient } from "@web/webclient/webclient";
import { session } from "@web/session";

const parking = session.uth_parking;
const parkingRoot = "uth_parking.parking_root";
const settingsRoot = "base.menu_administration";
const groups = [
    {
        title: "Vận hành",
        items: [
            ["menu_dash", "Tổng quan", "fa-tachometer"],
            ["menu_in", "Xe vào", "fa-sign-in"],
            ["menu_out", "Xe ra & thu tiền", "fa-sign-out"],
            ["menu_zones", "Khu vực bãi xe", "fa-map-marker"],
            ["menu_tickets", "Vé gửi xe", "fa-ticket"],
            ["menu_vehicles", "Phương tiện", "fa-motorcycle"],
        ],
    },
    {
        title: "Báo cáo",
        items: [
            ["menu_payments", "Lịch sử giao dịch", "fa-history"],
            ["menu_revenue", "Doanh thu", "fa-bar-chart"],
            ["menu_counts", "Lượt gửi xe", "fa-list-alt"],
        ],
    },
    {
        title: "Cấu hình",
        items: [
            ["menu_accounts", "Quản lý tài khoản", "fa-users"],
            ["menu_operators", "Nhân viên bãi xe", "fa-id-card-o"],
            ["menu_fees", "Bảng giá", "fa-tag"],
            ["menu_personal_password", "Đổi mật khẩu", "fa-key"],
        ],
    },
];

class ParkingNavigation extends Component {
    static template = "uth_parking.Navigation";

    setup() {
        this.menu = useService("menu");
        this.action = useService("action");
        this.sessionName = user.name || user.login;
        this.config = parking;
        this.state = useState({
            collapsed: browser.localStorage.getItem("uth_parking.sidebar_collapsed") === "1",
            drawer: false,
            menu: "menu_dash",
            version: 0,
        });
        useBus(this.env.bus, "MENUS:APP-CHANGED", () => {
            this.state.version++;
            this.syncMenu();
        });
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", () => this.syncMenu());
        useExternalListener(window, "keydown", (event) => {
            if (event.key === "Escape" && this.state.drawer) {
                this.state.drawer = false;
                document.getElementById("uth-mobile-menu")?.focus();
            }
        });
        onMounted(() => this.syncMenu());
    }

    get sections() {
        const menuItems = new Map(this.menu.getAll().map((menu) => [menu.xmlid, menu]));
        return groups.map((group) => ({
            title: group.title,
            items: group.items
                .filter(([id]) => this.config.account_admin || !["menu_accounts", "menu_operators"].includes(id))
                .map(([id, name, icon]) => ({ id, name, icon, menu: menuItems.get("uth_parking." + id) }))
                .filter((item) => item.menu?.actionID),
        })).filter((group) => group.items.length);
    }

    get currentMenu() {
        return this.sections.flatMap((group) => group.items).find((item) => item.id === this.state.menu);
    }

    syncMenu() {
        const actionId = this.action.currentController?.action.id;
        const alias = this.config.aliases[actionId];
        const entry = this.sections.flatMap((group) => group.items).find((item) => item.menu.actionID === actionId);
        this.state.menu = alias || entry?.id || (actionId === this.config.home ? "menu_dash" : "");
    }

    select(item) {
        this.state.drawer = false;
        return this.menu.selectMenu(item.menu);
    }

    toggleCollapsed() {
        this.state.collapsed = !this.state.collapsed;
        browser.localStorage.setItem("uth_parking.sidebar_collapsed", this.state.collapsed ? "1" : "0");
    }
}

WebClient.components = { ...WebClient.components, ParkingNavigation };
patch(WebClient.prototype, {
    setup() {
        super.setup(...arguments);
        this.parkingLayout = useState({ app: this.menuService.getCurrentApp()?.xmlid });
        useBus(this.env.bus, "MENUS:APP-CHANGED", () => {
            this.parkingLayout.app = this.menuService.getCurrentApp()?.xmlid;
        });
    },
    get hasParkingShell() {
        return !!parking && !this.state.fullscreen
            && (!parking.technical || this.parkingLayout.app !== settingsRoot);
    },
    _loadDefaultApp() {
        if (parking) {
            const app = this.menuService.getApps().find((menu) => menu.xmlid === parkingRoot);
            if (app) {
                return this.menuService.selectMenu(app);
            }
        }
        return super._loadDefaultApp(...arguments);
    },
});
