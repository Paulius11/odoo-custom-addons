/** @odoo-module **/

import {Component} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";

/**
 * Char field for a button's method: a dropdown of the buttons on the model's form,
 * read from the record's `button_options` field (JSON list of [method, label]).
 */
export class ButtonPickerField extends Component {
    static template = "simple_approval.ButtonPickerField";
    static props = {...standardFieldProps};

    get value() {
        return this.props.record.data[this.props.name] || "";
    }

    get options() {
        let options = [];
        try {
            options = JSON.parse(this.props.record.data.button_options || "[]");
        } catch {
            options = [];
        }
        const list = options.map(([method, label]) => [
            method,
            label ? `${label} (${method})` : method,
        ]);
        if (this.value && !options.some(([method]) => method === this.value)) {
            list.push([this.value, `${this.value} (${_t("not on the form")})`]);
        }
        return list;
    }

    get label() {
        const option = this.options.find(([method]) => method === this.value);
        return option ? option[1] : this.value;
    }

    onChange(ev) {
        this.props.record.update({[this.props.name]: ev.target.value || false});
    }
}

registry.category("fields").add("simple_approval_button", {
    component: ButtonPickerField,
    displayName: _t("Button picker"),
    supportedTypes: ["char"],
});
