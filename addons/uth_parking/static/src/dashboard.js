/** @odoo-module **/
import { Component, onMounted, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { deserializeDateTime } from "@web/core/l10n/dates";

const number = new Intl.NumberFormat("vi-VN");

class ParkingDashboard extends Component {
    static template = "uth_parking.Dashboard";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ days: 30, revenueRange: "week", busy: false, error: "", data: null });
        onMounted(() => this.load());
    }

    async load() {
        if (this.state.busy) {
            return;
        }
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
            ["Xe đang gửi", number.format(x.occupied), "fa-motorcycle"],
            ["Xe vào hôm nay", number.format(x.today_in), "fa-sign-in"],
            ["Xe ra hôm nay", number.format(x.today_out), "fa-sign-out"],
        ];
        if (x.finance) {
            metrics.push(["Doanh thu hôm nay", this.formatValue(x.revenue_today, true), "fa-money"]);
        }
        return metrics;
    }

    get capacityMetrics() {
        const x = this.state.data;
        const metrics = [
            ["Sức chứa đang hoạt động", number.format(x.capacity)],
            ["Chỗ còn trống", number.format(x.free)],
            ["Tỷ lệ sử dụng", number.format(x.usage) + "%"],
        ];
        if (x.finance) {
            metrics.push(["Doanh thu tháng này", this.formatValue(x.revenue_month, true)]);
        }
        return metrics;
    }

    get charts() {
        const x = this.state.data;
        const items = [{ name: "Vào và ra trong 7 ngày", rows: x.daily, keys: ["entered", "exited"] }];
        if (x.finance) {
            const rows = this.state.revenueRange === "week" ? x.daily : x.monthly;
            items.push({ name: "Doanh thu", rows, keys: ["revenue"], money: true });
        }
        return items.map((chart) => ({
            ...chart,
            max: Math.max(1, ...chart.rows.flatMap((row) => chart.keys.map((key) => row[key]))),
        }));
    }

    percent(value, max) {
        return Math.round(value * 100 / max);
    }

    formatValue(value, monetary) {
        const formatted = number.format(value);
        return monetary ? formatted + "\u00a0VNĐ" : formatted;
    }

    formatDate(value) {
        return deserializeDateTime(value).setZone("Asia/Ho_Chi_Minh").toFormat("dd/MM/yyyy HH:mm");
    }

    stateLabel(state) {
        return { parked: "Đang gửi", done: "Đã trả xe", cancelled: "Đã hủy" }[state];
    }

    methodLabel(method) {
        return { cash: "Tiền mặt", transfer: "Chuyển khoản" }[method];
    }

    openHistory() {
        return this.action.doAction("uth_parking.action_payment");
    }

    openGate(key) {
        return this.action.doAction("uth_parking.action_gate_" + key);
    }
}
registry.category("actions").add("uth_parking.dashboard", ParkingDashboard);
