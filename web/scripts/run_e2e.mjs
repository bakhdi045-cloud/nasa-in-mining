// Runs the Playwright journeys against the real local API and guarantees a bounded, verifiable ending (see e2e_guard.mjs).
//
// Exit codes: 0 passed and ended by itself with the port free; N>0 Playwright's own code when tests failed;
// 2 port already occupied (not touched); 3 passed but an owned server had to be stopped; 4 timeout; 5 port still occupied by a
// listener that is not proven to be ours (left alone); 6 an owned process could not be terminated; 7 passed but the port state
// could not be established.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { EXIT, isAlive, listenerPids, probePort, terminateOwned, verdict } from "./e2e_guard.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const results = resolve(web, "test-results");
const PORT = 8799;
const TIMEOUT_MS = Number(process.env.E2E_TIMEOUT_MS ?? 15 * 60 * 1000);
const SERVER_FILE = resolve(results, "e2e-server.json");      // written by the server itself (nasa_in_mining serve --pid-file)
const LAUNCHER_FILE = resolve(results, "e2e-launcher.json");  // written by e2e/serve.mjs: its own pid and its child's pid

mkdirSync(results, { recursive: true });
const readJson = (f) => { try { return JSON.parse(readFileSync(f, "utf-8")); } catch { return null; } };
const log = { started_utc: new Date().toISOString(), port: PORT, timeout_ms: TIMEOUT_MS };

const before = await probePort(PORT);
log.port_before = before;
if (before === "occupied") {
  const who = listenerPids(PORT);
  console.error(`run_e2e: port ${PORT} is already occupied (listener pids: ${who.pids.join(", ") || "unidentified; inspection " + who.state}); not touching it.`);
  writeFileSync(resolve(results, "e2e-teardown.json"), JSON.stringify({ ...log, status: "foreign_port", exit_code: EXIT.FOREIGN_PORT }, null, 1));
  process.exit(EXIT.FOREIGN_PORT);
}
if (before === "unknown") console.error(`run_e2e: the state of port ${PORT} could not be established before the run (probe inconclusive); continuing, the ending will not be certified clean unless it is verified.`);
for (const f of [SERVER_FILE, LAUNCHER_FILE]) rmSync(f, { force: true });

const require = createRequire(import.meta.url);
const cli = require.resolve("@playwright/test/cli");
const t0 = Date.now();
const child = spawn(process.execPath, [cli, "test", ...process.argv.slice(2)], { cwd: web, stdio: "inherit", env: { ...process.env, E2E_SERVER_FILE: SERVER_FILE, E2E_LAUNCHER_FILE: LAUNCHER_FILE } });
let timedOut = false;
let terminationFailed = false;
const killOwned = () => {
  const out = [];
  for (const pid of [readJson(SERVER_FILE)?.pid, readJson(LAUNCHER_FILE)?.child_pid, readJson(LAUNCHER_FILE)?.launcher_pid].filter(Boolean)) {
    const r = terminateOwned(pid);
    out.push({ pid, ...r });
    if (!r.ok) terminationFailed = true;
  }
  return out;
};
const timer = setTimeout(() => {
  timedOut = true;
  const r = terminateOwned(child.pid);                  // the Playwright process we spawned
  if (!r.ok) terminationFailed = true;
  log.timeout_termination = r;
}, TIMEOUT_MS);

child.on("exit", async (code, signal) => {
  clearTimeout(timer);
  const cleaned = [];
  const server = readJson(SERVER_FILE);
  const launcher = readJson(LAUNCHER_FILE);
  const owned = [server?.pid, launcher?.child_pid, launcher?.launcher_pid].filter(Boolean);
  const aliveAtEnd = owned.filter((p) => isAlive(p));
  if (aliveAtEnd.length) cleaned.push(...killOwned());
  // wait briefly for the port to be released, then probe again (no privilege needed)
  let after = await probePort(PORT);
  for (let i = 0; i < 8 && after === "occupied"; i++) { await new Promise((r) => setTimeout(r, 500)); after = await probePort(PORT); }
  const who = after === "occupied" ? listenerPids(PORT) : { state: "n/a", pids: [] };
  const v = verdict({ playwrightExit: code, timedOut, terminationFailed, portAfter: after, ownedServerAliveAtEnd: false, cleaned });
  const result = { ...log, ended_utc: new Date().toISOString(), duration_s: Math.round((Date.now() - t0) / 1000), playwright_exit_code: code, signal, timed_out: timedOut,
                   owned_pids: owned, owned_alive_when_playwright_ended: aliveAtEnd, owned_cleanup: cleaned, port_after: after,
                   listener_pids_after: who.pids, listener_inspection: who.state, ...v, exit_code: v.exitCode };
  writeFileSync(resolve(results, "e2e-teardown.json"), JSON.stringify(result, null, 1));
  console.log("run_e2e:", JSON.stringify({ status: v.status, autonomous: v.autonomous, exit_code: v.exitCode, duration_s: result.duration_s, port_after: after, notes: v.notes }));
  process.exit(v.exitCode);
});
