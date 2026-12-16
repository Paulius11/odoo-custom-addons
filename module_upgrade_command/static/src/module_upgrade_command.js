import {registry} from "@web/core/registry";
import {user} from "@web/core/user";
import {useEnv} from "@web/owl2/utils";

// Kept in English on purpose: the palette fuzzy-matches the typed text against
// the command name, so a translated name would stop matching "upgrade ...".
const KEYWORD = "upgrade";
const FIELDS = ["name", "shortdesc"];

export async function upgradeModules(env, modules) {
    const {action, orm, ui} = env.services;
    ui.block({message: `Upgrading ${modules.map((m) => m.name).join(", ")}...`});
    let result = null;
    try {
        result = await orm.call("ir.module.module", "button_immediate_upgrade", [
            modules.map((m) => m.id),
        ]);
    } finally {
        ui.unblock();
    }
    // Core answers with an act_url to /odoo (or a reload to the first root menu),
    // both of which send the user home; a plain reload keeps the current URL.
    // Any other action (a pending configuration wizard) still runs.
    const goesHome =
        !result ||
        result.tag === "reload" ||
        (result.type === "ir.actions.act_url" && result.url === "/odoo");
    await action.doAction(
        goesHome ? {type: "ir.actions.client", tag: "reload"} : result
    );
}

export async function listCommands(env, searchValue) {
    const [keyword, ...rest] = searchValue.trim().split(/\s+/);
    if (keyword.toLowerCase() !== KEYWORD || !user.isSystem) {
        return [];
    }
    const {orm} = env.services;
    // "upgrade sale, stock, acc": the names before the last comma must be exact
    // installed names, the last one is searched like a single module.
    const parts = rest.join(" ").split(",").map((part) => part.trim());
    const term = parts.pop();
    const names = [...new Set(parts.filter(Boolean))];
    let picked = [];
    if (names.length) {
        const found = await orm.searchRead(
            "ir.module.module",
            [
                ["state", "=", "installed"],
                ["name", "in", names],
            ],
            FIELDS
        );
        // Typed order: the palette drops commands whose name does not match it
        picked = names.map((name) => found.find((m) => m.name === name));
        if (picked.includes(undefined)) {
            return [];
        }
    }
    const modules = await orm.searchRead(
        "ir.module.module",
        [
            ["state", "=", "installed"],
            ["id", "not in", picked.map((m) => m.id)],
            "|",
            ["name", "ilike", term],
            ["shortdesc", "ilike", term],
        ],
        FIELDS,
        {limit: 20, order: "name"}
    );
    return modules.map((module) => {
        const selected = [...picked, module];
        return {
            name: `Upgrade ${selected.map((m) => m.name).join(", ")} (${module.shortdesc})`,
            action() {
                // Not awaited: the palette closes and BlockUI shows the progress.
                upgradeModules(env, selected);
            },
        };
    });
}

export const moduleUpgradeProvider = {
    provide({searchValue}) {
        // Raw env services, not useService(): those reject once the palette
        // closes, which happens while the upgrade is still running.
        return listCommands(useEnv(), searchValue);
    },
};

registry.category("command_provider").add("module_upgrade_command", moduleUpgradeProvider);
