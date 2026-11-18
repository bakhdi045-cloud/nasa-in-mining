// Runs the Playwright journeys against the real local API and guarantees a bounded, verifiable ending (see e2e_guard.mjs, orchestrate()).
//
// The runner returns within  timeout + grace + final checks  whatever the supervised process does and whatever the operating system
// refuses: the end never waits for the child's "exit" event, and a failed termination is reported (exit code 6, surviving pids, port
// state verified or explicitly unknown), never hidden. A process is terminated only if this run proved it is its own.
//
// Exit codes: 0 passed and ended by itself with the port free; N>0 Playwright's own code when tests failed;
// 2 port already occupied (not touched); 3 passed but an owned process had to be stopped by the runner; 4 timeout (terminated and verified);
// 5 port still occupied by a listener not proven to be ours (left alone); 6 an owned process could not be terminated or is still alive;
// 7 passed but the port state could not be established; 8 the final checks did not finish within their bound.
//
// Test seams (used only by scripts/e2e_guard.test.mjs): E2E_RUNNER_CMD (JSON array replacing the Playwright command),
// E2E_RUNNER_REFUSE_TERMINATION=1 (terminations are refused, as a restricted Windows environment may do), E2E_RESULTS_DIR, E2E_PORT,
// E2E_TIMEOUT_MS, E2E_GRACE_MS.
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { EXIT, isAlive, listenerPids, orchestrate, probePort, spawnChild, terminateOwned } from "./e2e_guard.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const results = process.env.E2E_RESULTS_DIR ? resolve(process.env.E2E_RESULTS_DIR) : resolve(web, "test-results");
const PORT = Number(process.env.E2E_PORT ?? 8799);
const TIMEOUT_MS = Number(process.env.E2E_TIMEOUT_MS ?? 15 * 60 * 1000);
const GRACE_MS = Number(process.env.E2E_GRACE_MS ?? 10000);
const SERVER_FILE = resolve(results, "e2e-server.json");      // written by the server itself (nasa_in_mining serve --pid-file)
const LAUNCHER_FILE = resolve(results, "e2e-launcher.json");  // written by e2e/serve.mjs: its own pid and its child's pid

mkdirSync(results, { recursive: true });
const readJson = (f) => { try { return JSON.parse(readFileSync(f, "utf-8")); } catch { return null; } };
const REPORT = resolve(results, "e2e-teardown.json");

const before = await probePort(PORT);
if (before === "occupied") {
  const who = listenerPids(PORT);
  console.error(`run_e2e: port ${PORT} is already occupied (listener pids: ${who.pids.join(", ") || "unidentified; inspection " + who.state}); not touching it.`);
  writeFileSync(REPORT, JSON.stringify({ started_utc: new Date().toISOString(), port: PORT, port_before: before, status: "foreign_port", exit_code: EXIT.FOREIGN_PORT }, null, 1));
  process.exit(EXIT.FOREIGN_PORT);
}
if (before === "unknown") console.error(`run_e2e: the state of port ${PORT} could not be established before the run (probe inconclusive); the ending is certified clean only if it is verified.`);
for (const f of [SERVER_FILE, LAUNCHER_FILE]) rmSync(f, { force: true });

let command;
if (process.env.E2E_RUNNER_CMD) command = JSON.parse(process.env.E2E_RUNNER_CMD);
else command = [process.execPath, createRequire(import.meta.url).resolve("@playwright/test/cli"), "test", ...process.argv.slice(2)];
const refuse = process.env.E2E_RUNNER_REFUSE_TERMINATION === "1";
const terminate = refuse ? (pid) => ({ ok: !isAlive(pid), detail: isAlive(pid) ? "termination refused by the environment (simulated)" : "already gone" }) : terminateOwned;

const result = await orchestrate({
  port: PORT, timeoutMs: TIMEOUT_MS, graceMs: GRACE_MS, terminate, alive: isAlive,
  probe: (p) => probePort(p), listeners: (p) => listenerPids(p),
  start: () => spawnChild(command[0], command.slice(1), { cwd: web, stdio: "inherit", env: { ...process.env, E2E_SERVER_FILE: SERVER_FILE, E2E_LAUNCHER_FILE: LAUNCHER_FILE } }),
  readRecords: () => {
    const s = readJson(SERVER_FILE), l = readJson(LAUNCHER_FILE), out = [];
    if (s) out.push({ pid: s.pid, started_utc: s.started_utc, role: "server (pid file written by the server itself)" });
    if (l) out.push({ pid: l.child_pid, started_utc: l.started_utc, role: "launcher's child (written by e2e/serve.mjs)" }, { pid: l.launcher_pid, started_utc: l.started_utc, role: "launcher (written by e2e/serve.mjs)" });
    return out;
  },
  writeReport: (r) => writeFileSync(REPORT, JSON.stringify(r, null, 1)),
});
console.log("run_e2e:", JSON.stringify({ status: result.status, autonomous: result.autonomous, exit_code: result.exit_code, duration_s: result.duration_s, port_after: result.port_after,
  owned_survivors: result.owned_survivors, notes: result.notes }));
process.exit(result.exit_code);                                   // never waits for handles of a supervised process that survived
