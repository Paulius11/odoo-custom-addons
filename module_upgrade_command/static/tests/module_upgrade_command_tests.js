/** @odoo-module **/
import {
    moduleUpgradeProvider,
    upgradeModule,
} from "@module_upgrade_command/module_upgrade_command";

/** A fake env that records every service call in `calls` */
function makeEnv({isSystem = true, modules = [], upgradeResult = null, upgradeError = null}) {
    const calls = [];
    const env = {
        services: {
            user: {isSystem},
            orm: {
                async searchRead(...args) {
                    calls.push(["searchRead", ...args]);
                    return modules;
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
            await upgradeModule(env, MODULE);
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
        await upgradeModule(env, MODULE);
        assert.deepEqual(calls.at(-1), ["doAction", wizard]);
    });

    QUnit.test("a failed upgrade unblocks the screen and keeps the error", async (assert) => {
        const {env, calls} = makeEnv({upgradeError: new Error("boom")});
        await assert.rejects(upgradeModule(env, MODULE), /boom/);
        assert.deepEqual(
            calls.map((c) => c[0]),
            ["block", "call", "unblock"],
            "no page change after an error"
        );
    });
});
