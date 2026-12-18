import {TestEPos} from "@point_of_sale/backend/test_epos/test_epos";
import {patch} from "@web/core/utils/patch";

patch(TestEPos.prototype, {
    /** Core's Test button does nothing for other types: ours prints through the server */
    async _printTo(printer_id = null) {
        const printer = await this.getPrinterDataEPos(printer_id);
        if (printer.printer_type !== "escpos_network") {
            return super._printTo(...arguments);
        }
        let id = printer_id;
        if (!id) {
            // The form: the server prints to the saved address
            if (!(await this.props.record.save())) {
                return;
            }
            id = this.props.record.resId;
        }
        const result = await this.orm.call("pos.printer", "escpos_test_print", [[id]]);
        this.notification.add(result.message, {type: result.result ? "success" : "danger"});
    },
});
