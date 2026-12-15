/** @odoo-module **/
import { Component, onMounted, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { user } from "@web/core/user";
import { session } from "@web/session";

const number = new Intl.NumberFormat("vi-VN");

class ParkingReport extends Component {
    static template = "uth_parking.Report";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.report = this.constructor.report;
        const storageKey = `uth_parking.${session.db}.${user.userId}.${this.report.id}`;
        this.periodKey = `${storageKey}.period`;
        this.sourceKey = `${storageKey}.source`;
        this.loadSequence = 0;
        this.periods = [
            ["today", "Hôm nay"],
            ["week", "7 ngày qua"],
            ["month", "Tháng này"],
            ["previous_month", "Tháng trước"],
            ["all", "Tất cả"],
        ];
        const rememberedPeriod = browser.sessionStorage.getItem(this.periodKey);
        const rememberedSource = browser.sessionStorage.getItem(this.sourceKey);
        this.state = useState({
            period: this.periods.some(([id]) => id === rememberedPeriod) ? rememberedPeriod : "month",
            source: ["operation", "demo", "unknown", "all"].includes(rememberedSource) ? rememberedSource : "operation",
            data: null,
            busy: false,
            opening: false,
            error: "",
        });
        onMounted(() => this.load());
    }

    async load(period = this.state.period, source = this.state.source) {
        const request = ++this.loadSequence;
        if (period !== this.state.period || source !== this.state.source) {
            this.state.period = period;
            this.state.source = source;
            this.state.data = null;
        }
        this.state.busy = true;
        this.state.error = "";
        try {
            const data = await this.orm.call(this.report.model, this.report.summary, [period, source]);
            if (request === this.loadSequence) {
                this.state.data = data;
                browser.sessionStorage.setItem(this.periodKey, period);
                browser.sessionStorage.setItem(this.sourceKey, source);
            }
        } catch (error) {
            if (request === this.loadSequence) {
                this.state.error = error.data?.message || "Chưa tải được báo cáo. Vui lòng thử lại.";
            }
        } finally {
            if (request === this.loadSequence) {
                this.state.busy = false;
            }
        }
    }

    changeSource(event) {
        return this.load(this.state.period, event.target.value);
    }

    async openDetails(advanced) {
        if (this.state.busy || this.state.opening) {
            return;
        }
        this.state.opening = true;
        this.state.error = "";
        try {
            const action = await this.orm.call(
                this.report.model, this.report.details, [this.state.period, advanced, this.state.source]
            );
            await this.action.doAction(action);
        } catch (error) {
            this.state.error = error.data?.message || "Chưa mở được bảng chi tiết.";
        } finally {
            this.state.opening = false;
        }
    }

    format(value, currency = false) {
        return number.format(value) + (currency ? "\u00a0VNĐ" : "");
    }
}

class ParkingRevenue extends ParkingReport {
    static report = {
        id: "revenue",
        monetary: true,
        model: "parking.payment",
        summary: "revenue_summary",
        details: "open_revenue_details",
        title: "Doanh thu bãi xe",
        description: "Xem tiền đã thu theo thời gian và phương thức thanh toán.",
        rowTitle: "Số tiền thu theo",
        dateHeading: "thu",
        unit: "Đơn vị VNĐ",
        detailButton: "Xem từng giao dịch",
        empty: "Chưa có giao dịch đã thanh toán trong khoảng này.",
        metrics: [
            ["total", "Tổng tiền đã thu", true],
            ["cash", "Tiền mặt", true],
            ["transfer", "Chuyển khoản", true],
            ["count", "Lượt đã thanh toán"],
        ],
        columns: [["cash", "Tiền mặt"], ["transfer", "Chuyển khoản"], ["total", "Tổng đã thu"]],
    };
}

class ParkingVisits extends ParkingReport {
    static report = {
        id: "visits",
        model: "parking.ticket",
        summary: "visits_summary",
        details: "open_visits_details",
        title: "Lượt gửi xe",
        description: "Chọn kỳ xem để biết có bao nhiêu lượt xe vào và hiện mỗi vé đang ở trạng thái nào.",
        rowTitle: "Lượt xe vào theo",
        dateHeading: "vào",
        unit: "Tổng lượt vào tính theo ngày xe vào, gồm cả vé đã hủy.",
        detailButton: "Xem từng vé",
        empty: "Không có lượt xe vào trong khoảng thời gian này.",
        metrics: [
            ["total", "Tổng lượt vào"],
            ["parked", "Đang gửi"],
            ["done", "Đã trả xe"],
            ["cancelled", "Đã hủy"],
        ],
        columns: [
            ["parked", "Đang gửi"],
            ["done", "Đã trả xe"],
            ["cancelled", "Đã hủy"],
            ["total", "Tổng lượt vào"],
        ],
    };
}

registry.category("actions").add("uth_parking.revenue", ParkingRevenue);
registry.category("actions").add("uth_parking.visits", ParkingVisits);
