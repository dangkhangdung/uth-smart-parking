/** @odoo-module **/
import { Component, onMounted, useState } from "@odoo/owl";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { deserializeDateTime } from "@web/core/l10n/dates";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

class ParkingAccounts extends Component {
    static template = "uth_parking.Accounts";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.dialog = useService("dialog");
        this.state = useState({
            query: "", role: "all", status: "all", data: null, editor: null,
            busy: true, error: "", secret: null,
        });
        onMounted(() => this.load());
    }

    formatDate(value) {
        return deserializeDateTime(value).setZone("Asia/Ho_Chi_Minh").toFormat("dd/MM/yyyy HH:mm");
    }

    async load(page = 0) {
        const { query, role, status } = this.state;
        this.state.busy = true;
        this.state.error = "";
        try {
            this.state.data = await this.orm.call("parking.account", "accounts", [query, role, status, page]);
        } catch (error) {
            this.state.data = null;
            this.state.error = error.data?.message || "Không tải được danh sách tài khoản.";
        } finally {
            this.state.busy = false;
        }
    }

    edit(account = null) {
        this.state.secret = null;
        this.state.error = "";
        this.state.editor = account ? { id: account.id, name: account.name, login: account.login } : { name: "", login: "" };
    }

    save() {
        const { id, name, login } = this.state.editor;
        return id ? this.change("update_guard", [id, name, login]) : this.change("create_guard", [name, login]);
    }

    confirm(account, reset = false) {
        const verb = reset ? "Đặt lại mật khẩu" : (account.active ? "Khóa tài khoản" : "Mở khóa tài khoản");
        this.dialog.add(ConfirmationDialog, {
            title: verb,
            body: `${verb} cho ${account.login}?`,
            confirmLabel: verb,
            confirm: () => reset
                ? this.change("reset_guard_password", [account.id])
                : this.change("set_guard_active", [account.id, !account.active]),
        });
    }

    async change(method, args) {
        if (this.state.busy) {
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        this.state.secret = null;
        try {
            const result = await this.orm.call("parking.account", method, args);
            this.state.editor = null;
            if (result.password) {
                this.state.secret = result;
            }
            await this.load(this.state.data.page);
        } catch (error) {
            this.state.error = error.data?.message || "Chưa lưu được thay đổi tài khoản.";
        } finally {
            this.state.busy = false;
        }
    }
}

class ParkingPersonalPassword extends Component {
    static template = "uth_parking.PersonalPassword";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.state = useState({ current: "", password: "", confirmation: "", busy: false, error: "", done: false });
    }

    async save() {
        if (this.state.busy) {
            return;
        }
        if (this.state.password !== this.state.confirmation) {
            this.state.error = "Hai lần nhập mật khẩu mới chưa giống nhau.";
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        try {
            await this.orm.call("parking.account", "change_own_password", [this.state.current, this.state.password]);
            Object.assign(this.state, { current: "", password: "", confirmation: "", done: true });
        } catch (error) {
            this.state.error = error.data?.message || "Chưa đổi được mật khẩu.";
        } finally {
            this.state.busy = false;
        }
    }
}

registry.category("actions").add("uth_parking.accounts", ParkingAccounts);
registry.category("actions").add("uth_parking.personal_password", ParkingPersonalPassword);
