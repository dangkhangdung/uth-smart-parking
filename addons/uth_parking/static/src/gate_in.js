import { registry } from "@web/core/registry";
import { FormController } from "@web/views/form/form_controller";
import { formView } from "@web/views/form/form_view";

class ParkingGateInController extends FormController {
    async beforeLeave() {
        // Leaving Xe v?o abandons the draft. The confirm button still saves and validates it.
        await this.model.root.discard();
    }
}

registry.category("views").add("uth_parking_gate_in", {
    ...formView,
    Controller: ParkingGateInController,
});
