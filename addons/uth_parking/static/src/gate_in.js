import { useExternalListener } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { FormController } from "@web/views/form/form_controller";
import { formView } from "@web/views/form/form_view";

class ParkingGateController extends FormController {
    async beforeLeave() {
        await this.model.root.discard();
    }

    // Gate drafts are temporary. Only a gate action should save a draft.
    beforeVisibilityChange() {}
    beforeUnload() {}
}

class ParkingGateOutController extends ParkingGateController {
    setup() {
        super.setup();
        useExternalListener(window, "keydown", (event) => {
            const field = event.target;
            if (
                event.key !== "Enter" ||
                event.isComposing ||
                event.altKey ||
                event.ctrlKey ||
                event.metaKey ||
                event.shiftKey ||
                !field.matches?.('.uth-gate-lookup .o_field_widget[name="query"] input') ||
                !this.rootRef.el?.contains(field)
            ) {
                return;
            }
            event.preventDefault();
            event.stopPropagation();
            if (!event.repeat) {
                this.rootRef.el.querySelector('button[name="action_find"]')?.click();
            }
        }, { capture: true });
    }
}

registry.category("views")
    .add("uth_parking_gate_in", { ...formView, Controller: ParkingGateController })
    .add("uth_parking_gate_out", { ...formView, Controller: ParkingGateOutController });
