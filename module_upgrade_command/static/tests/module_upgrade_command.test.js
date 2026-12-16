import {describe, expect, test} from "@odoo/hoot";
import {patchWithCleanup} from "@web/../tests/web_test_helpers";
import {user} from "@web/core/user";
import {
    moduleUpgradeProvider,
    upgradeModules,
} from "@module_upgrade_command/module_upgrade_command";

/** A fake env that records every service call in `calls`; `modules` may be a function of the domain */
function makeEnv({modules = [], upgradeResult = null, upgradeError = null}) {
    const calls = [];
    const env = {
        services: {
            orm: {
                async searchRead(...args) {
                    calls.push(["searchRead", ...args]);
                    return typeof modules === "function" ? modules(args[1]) : modules;
                },
                async call(...args) {
                    calls.push(["call", ...args]);
                    if (upgradeError) {
                        throw upgradeError;
                    }
                    return upgradeResult;
                },
            },
            ui: {
                block: () => calls.push(["block"]),
                unblock: () => calls.push(["unblock"]),
            },
            action: {
                async doAction(action) {
                    calls.push(["doAction", action]);
                },
            },
        },
    };
    return {env, calls};
}

const MODULE = {id: 7, name: "sale", shortdesc: "Sales"};
const STOCK = {id: 9, name: "stock", shortdesc: "Inventory"};
const RELOAD = {type: "ir.actions.client", tag: "reload"};

describe("module_upgrade_command", () => {
    test("only searches that start with 'upgrade' list modules", async () => {
        patchWithCleanup(user, {isSystem: true});
        const {env, calls} = makeEnv({modules: [MODULE]});
        for (const searchValue of ["", "sale", "upgradesale", "debug upgrade"]) {
            expect(await moduleUpgradeProvider.provide(env, {searchValue})).toEqual([]);
        }
        expect(calls).toEqual([], {message: "no RPC for other searches"});
    });

    test("non-admins get no upgrade commands", async () => {
        patchWithCleanup(user, {isSystem: false});
        const {env, calls} = makeEnv({modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "upgrade sale",
        });
        expect(commands).toEqual([]);
        expect(calls).toEqual([]);
    });

    test("lists installed modules matching name or title", async () => {
        patchWithCleanup(user, {isSystem: true});
        const {env, calls} = makeEnv({modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "  UPGRADE  sales  team ",
        });
        expect(commands.map((c) => c.name)).toEqual(["Upgrade sale (Sales)"]);
        const [, model, domain] = calls[0];
        expect(model).toBe("ir.module.module");
        expect(domain).toEqual([
            ["state", "=", "installed"],
            ["id", "not in", []],
            "|",
            ["name", "ilike", "sales team"],
            ["shortdesc", "ilike", "sales team"],
        ]);
    });

    test("the core redirect home becomes a reload of the same page", async () => {
        for (const upgradeResult of [
            {type: "ir.actions.act_url", target: "self", url: "/odoo"},
            {type: "ir.actions.client", tag: "reload", params: {menu_id: 1}},
        ]) {
            const {env, calls} = makeEnv({upgradeResult});
            await upgradeModules(env, [MODULE]);
            expect(calls).toEqual([
                ["block"],
                ["call", "ir.module.module", "button_immediate_upgrade", [[7]]],
                ["unblock"],
                ["doAction", RELOAD],
            ]);
        }
    });

    test("a configuration wizard after the upgrade still opens", async () => {
        const wizard = {type: "ir.actions.act_window", res_model: "res.config", target: "new"};
        const {env, calls} = makeEnv({upgradeResult: wizard});
        await upgradeModules(env, [MODULE]);
        expect(calls.at(-1)).toEqual(["doAction", wizard]);
    });

    test("a failed upgrade unblocks the screen and keeps the error", async () => {
        const {env, calls} = makeEnv({upgradeError: new Error("boom")});
        await expect(upgradeModules(env, [MODULE])).rejects.toThrow(/boom/);
        expect(calls.map((c) => c[0])).toEqual(["block", "call", "unblock"], {
            message: "no page change after an error",
        });
    });

    test("names before the last comma are exact, the last one is searched", async () => {
        patchWithCleanup(user, {isSystem: true});
        const {env, calls} = makeEnv({
            modules: (domain) => (domain.some((leaf) => leaf[1] === "in") ? [MODULE] : [STOCK]),
        });
        const commands = await moduleUpgradeProvider.provide(env, {searchValue: "upgrade sale ,, sale, inv"});
        expect(commands.map((c) => c.name)).toEqual(["Upgrade sale, stock (Inventory)"]);
        expect(calls[0][2]).toEqual([
            ["state", "=", "installed"],
            ["name", "in", ["sale"]],
        ]);
        expect(calls[1][2]).toEqual([
            ["state", "=", "installed"],
            ["id", "not in", [7]],
            "|",
            ["name", "ilike", "inv"],
            ["shortdesc", "ilike", "inv"],
        ]);
    });

    test("the command keeps the typed order of the names", async () => {
        patchWithCleanup(user, {isSystem: true});
        const MAIL = {id: 3, name: "mail", shortdesc: "Discuss"};
        const {env} = makeEnv({
            modules: (domain) => (domain.some((leaf) => leaf[1] === "in") ? [MAIL, STOCK] : [MODULE]),
        });
        const commands = await moduleUpgradeProvider.provide(env, {searchValue: "upgrade stock, mail, sal"});
        expect(commands.map((c) => c.name)).toEqual(["Upgrade stock, mail, sale (Sales)"]);
    });

    test("an unknown name before a comma lists nothing", async () => {
        patchWithCleanup(user, {isSystem: true});
        const {env, calls} = makeEnv({modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {searchValue: "upgrade sale, nosuch, st"});
        expect(commands).toEqual([]);
        expect(calls.length).toBe(1, {message: "no search for the last name"});
    });

    test("several modules upgrade in one call", async () => {
        const {env, calls} = makeEnv({});
        await upgradeModules(env, [MODULE, STOCK]);
        expect(calls[1]).toEqual(["call", "ir.module.module", "button_immediate_upgrade", [[7, 9]]]);
        expect(calls.at(-1)).toEqual(["doAction", RELOAD]);
    });
});
