/** @odoo-module **/
import { SelectMenu } from "@web/core/select_menu/select_menu";
import { registry } from "@web/core/registry";
import { SelectionField, selectionField } from "@web/views/fields/selection/selection_field";

class VehicleSelectMenu extends SelectMenu {
    onSearchInput(event) {
        this.state.searchValue = event.target.value;
        return this.onInput(this.state.searchValue);
    }
}

class VehicleChoiceField extends SelectionField {
    static components = { SelectMenu: VehicleSelectMenu };
    static template = "uth_parking.VehicleChoiceField";
}

registry.category("fields").add("uth_vehicle_choice", {
    ...selectionField,
    component: VehicleChoiceField,
});
