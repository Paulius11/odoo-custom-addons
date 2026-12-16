/** @odoo-module **/
import {
    moduleUpgradeProvider,
    upgradeModules,
} from "@module_upgrade_command/module_upgrade_command";

/** A fake env that records every service call in `calls`; `modules` may be a function of the domain */
function makeEnv({isSystem = true, modules = [], upgradeResult = null, upgradeError = null}) {
    const calls = [];
    const env = {
        services: {
            user: {isSystem},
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

QUnit.module("module_upgrade_command", () => {
    QUnit.test("only searches that start with 'upgrade' list modules", async (assert) => {
        const {env, calls} = makeEnv({modules: [MODULE]});
        for (const searchValue of ["", "sale", "upgradesale", "debug upgrade"]) {
            assert.deepEqual(await moduleUpgradeProvider.provide(env, {searchValue}), []);
        }
        assert.deepEqual(calls, [], "no RPC for other searches");
    });

    QUnit.test("non-admins get no upgrade commands", async (assert) => {
        const {env, calls} = makeEnv({isSystem: false, modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "upgrade sale",
        });
        assert.deepEqual(commands, []);
        assert.deepEqual(calls, []);
    });

    QUnit.test("lists installed modules matching name or title", async (assert) => {
        const {env, calls} = makeEnv({modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "  UPGRADE  sales  team ",
        });
        assert.deepEqual(
            commands.map((c) => c.name),
            ["Upgrade sale (Sales)"]
        );
        const [, model, domain] = calls[0];
        assert.strictEqual(model, "ir.module.module");
        assert.deepEqual(domain, [
            ["state", "=", "installed"],
            ["id", "not in", []],
            "|",
            ["name", "ilike", "sales team"],
            ["shortdesc", "ilike", "sales team"],
        ]);
    });

    QUnit.test("the core redirect home becomes a reload of the same page", async (assert) => {
        for (const upgradeResult of [
            {type: "ir.actions.act_url", target: "self", url: "/web"},
            {type: "ir.actions.client", tag: "reload", params: {menu_id: 1}},
        ]) {
            const {env, calls} = makeEnv({upgradeResult});
            await upgradeModules(env, [MODULE]);
            assert.deepEqual(calls, [
                ["block"],
                ["call", "ir.module.module", "button_immediate_upgrade", [[7]]],
                ["unblock"],
                ["doAction", RELOAD],
            ]);
        }
    });

    QUnit.test("a configuration wizard after the upgrade still opens", async (assert) => {
        const wizard = {type: "ir.actions.act_window", res_model: "res.config", target: "new"};
        const {env, calls} = makeEnv({upgradeResult: wizard});
        await upgradeModules(env, [MODULE]);
        assert.deepEqual(calls.at(-1), ["doAction", wizard]);
    });

    QUnit.test("a failed upgrade unblocks the screen and keeps the error", async (assert) => {
        const {env, calls} = makeEnv({upgradeError: new Error("boom")});
        await assert.rejects(upgradeModules(env, [MODULE]), /boom/);
        assert.deepEqual(
            calls.map((c) => c[0]),
            ["block", "call", "unblock"],
            "no page change after an error"
        );
    });

    QUnit.test("names before the last comma are exact, the last one is searched", async (assert) => {
        const {env, calls} = makeEnv({
            modules: (domain) => (domain.some((leaf) => leaf[1] === "in") ? [MODULE] : [STOCK]),
        });
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "upgrade sale ,, sale, inv",
        });
        assert.deepEqual(
            commands.map((c) => c.name),
            ["Upgrade sale, stock (Inventory)"]
        );
        assert.deepEqual(calls[0][2], [
            ["state", "=", "installed"],
            ["name", "in", ["sale"]],
        ]);
        assert.deepEqual(calls[1][2], [
            ["state", "=", "installed"],
            ["id", "not in", [7]],
            "|",
            ["name", "ilike", "inv"],
            ["shortdesc", "ilike", "inv"],
        ]);
    });

    QUnit.test("the command keeps the typed order of the names", async (assert) => {
        const MAIL = {id: 3, name: "mail", shortdesc: "Discuss"};
        const {env} = makeEnv({
            modules: (domain) => (domain.some((leaf) => leaf[1] === "in") ? [MAIL, STOCK] : [MODULE]),
        });
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "upgrade stock, mail, sal",
        });
        assert.deepEqual(
            commands.map((c) => c.name),
            ["Upgrade stock, mail, sale (Sales)"]
        );
    });

    QUnit.test("an unknown name before a comma lists nothing", async (assert) => {
        const {env, calls} = makeEnv({modules: [MODULE]});
        const commands = await moduleUpgradeProvider.provide(env, {
            searchValue: "upgrade sale, nosuch, st",
        });
        assert.deepEqual(commands, []);
        assert.strictEqual(calls.length, 1, "no search for the last name");
    });

    QUnit.test("several modules upgrade in one call", async (assert) => {
        const {env, calls} = makeEnv({});
        await upgradeModules(env, [MODULE, STOCK]);
        assert.deepEqual(calls[1], ["call", "ir.module.module", "button_immediate_upgrade", [[7, 9]]]);
        assert.deepEqual(calls.at(-1), ["doAction", RELOAD]);
    });
});
