import {registry} from "@web/core/registry";
import {user} from "@web/core/user";
import {useEnv} from "@web/owl2/utils";

// Kept in English on purpose: the palette fuzzy-matches the typed text against
// the command name, so a translated name would stop matching "upgrade ...".
const KEYWORD = "upgrade";

export async function upgradeModule(env, module) {
    const {action, orm, ui} = env.services;
    ui.block({message: `Upgrading ${module.name}...`});
    let result = null;
    try {
        result = await orm.call("ir.module.module", "button_immediate_upgrade", [
            [module.id],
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
    const term = rest.join(" ");
    const modules = await env.services.orm.searchRead(
        "ir.module.module",
        [
            ["state", "=", "installed"],
            "|",
            ["name", "ilike", term],
            ["shortdesc", "ilike", term],
        ],
        ["name", "shortdesc"],
        {limit: 20, order: "name"}
    );
    return modules.map((module) => ({
        name: `Upgrade ${module.name} (${module.shortdesc})`,
        action() {
            // Not awaited: the palette closes and BlockUI shows the progress.
            upgradeModule(env, module);
        },
    }));
}

export const moduleUpgradeProvider = {
    provide({searchValue}) {
        // Raw env services, not useService(): those reject once the palette
        // closes, which happens while the upgrade is still running.
        return listCommands(useEnv(), searchValue);
    },
};

registry.category("command_provider").add("module_upgrade_command", moduleUpgradeProvider);
