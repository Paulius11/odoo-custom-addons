import {EscPosNetworkPrinter} from "@simple_pos_escpos_printer/app/escpos_printer";
import {PosTicketPrinterPlugin} from "@point_of_sale/app/plugins/pos_ticket_printer_plugin";
import {patch} from "@web/core/utils/patch";

patch(PosTicketPrinterPlugin.prototype, {
    /** Receipt and preparation printers of our type */
    async createPrinterInstance(printer) {
        if (printer.printer_type === "escpos_network") {
            return new EscPosNetworkPrinter({printer});
        }
        return super.createPrinterInstance(...arguments);
    },
});
