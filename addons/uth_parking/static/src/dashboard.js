/** @odoo-module **/
import { Component, onMounted, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { deserializeDateTime } from "@web/core/l10n/dates";

const number = new Intl.NumberFormat("vi-VN");
const money = new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" });

class ParkingDashboard extends Component {
    static template = "uth_parking.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ days: 30, busy: false, error: "", data: null });
        onMounted(() => this.load());
    }

    async load() {
        this.state.busy = true;
        this.state.error = "";
        try {
            this.state.data = await this.orm.call("parking.ticket", "dashboard_data", [this.state.days]);
        } catch (error) {
            this.state.error = error.data?.message || "Chưa tải được số liệu. Vui lòng thử lại.";
        } finally {
            this.state.busy = false;
        }
    }

    changeRange(event) {
        this.state.days = Number(event.target.value);
        return this.load();
    }

    get metrics() {
        const x = this.state.data;
        const metrics = [
            ["Sức chứa đang hoạt động", number.format(x.capacity), "fa-th"],
            ["Xe đang gửi", number.format(x.occupied), "fa-motorcycle"],
            ["Chỗ còn trống", number.format(x.free), "fa-map-marker"],
            ["Tỷ lệ sử dụng", number.format(x.usage) + "%", "fa-pie-chart"],
            ["Xe vào hôm nay", number.format(x.today_in), "fa-sign-in"],
            ["Xe ra hôm nay", number.format(x.today_out), "fa-sign-out"],
        ];
        if (x.finance) {
            metrics.push(["Doanh thu hôm nay", money.format(x.revenue_today), "fa-money"],
                         ["Doanh thu tháng này", money.format(x.revenue_month), "fa-calendar"],
                         ["Sinh viên đã đăng ký", number.format(x.students), "fa-graduation-cap"]);
        }
        return metrics;
    }

    get charts() {
        const x = this.state.data;
        const items = [{ name: "Vào và ra trong 7 ngày", rows: x.daily, keys: ["entered", "exited"] }];
        if (x.finance) items.push(
            { name: "Doanh thu 7 ngày", rows: x.daily, keys: ["revenue"], money: true },
            { name: "Doanh thu 12 tháng", rows: x.monthly, keys: ["revenue"], money: true },
        );
        return items;
    }

    percent(rows, keys, value) {
        const max = Math.max(1, ...rows.flatMap((row) => keys.map((key) => row[key])));
        return Math.round(value * 100 / max);
    }

    formatValue(value, monetary) {
        return (monetary ? money : number).format(value);
    }

    formatDate(value) {
        return deserializeDateTime(value).setZone("Asia/Ho_Chi_Minh").toFormat("dd/MM/yyyy HH:mm");
    }

    stateLabel(state) {
        return { parked: "Đang gửi", done: "Đã hoàn tất", cancelled: "Đã hủy" }[state];
    }

    openGate(key) {
        return this.action.doAction("uth_parking.action_gate_" + key);
    }
}
registry.category("actions").add("uth_parking.dashboard", ParkingDashboard);
