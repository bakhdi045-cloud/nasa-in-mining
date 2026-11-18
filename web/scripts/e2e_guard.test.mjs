// Targeted checks of the E2E runner's failure branches (foreign port, denied inspection, failing termination, a test process that
// does not end). Run: npm run test:launcher
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import net from "node:net";
import { dirname, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { EXIT, listenerPids, probePort, runBounded, terminateOwned, verdict } from "./e2e_guard.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const listen = (port = 0) => new Promise((res) => { const s = net.createServer(); s.listen(port, "127.0.0.1", () => res(s)); });
const fake = (o) => () => ({ status: 0, stdout: "", stderr: "", signal: null, error: null, ...o });

test("a foreign listener is seen as occupied, a closed port as free, an inconclusive probe as unknown", async () => {
  const s = await listen();
  const port = s.address().port;
  assert.equal(await probePort(port), "occupied");
  await new Promise((r) => s.close(r));
  assert.equal(await probePort(port), "free");
  const hang = () => { const e = new net.Socket(); e.connect = () => e; return e; };          // never connects, never errors
  assert.equal(await probePort(9, "127.0.0.1", 50, hang), "unknown");
});

test("a denied, silent or timed-out inspection is UNKNOWN, never free", () => {
  const denied = listenerPids(8799, { platform: "win32", exec: fake({ status: 1, stderr: "Access is denied." }) });
  assert.equal(denied.state, "unknown");
  const timeout = listenerPids(8799, { platform: "win32", exec: fake({ status: null, error: Object.assign(new Error("spawnSync netstat ETIMEDOUT"), { code: "ETIMEDOUT" }) }) });
  assert.equal(timeout.state, "unknown");
  const silentOk = listenerPids(8799, { platform: "win32", exec: fake({ status: 0, stdout: "Active Connections\n" }) });
  assert.equal(silentOk.state, "free");                                                      // inspection succeeded and shows nothing
  const seen = listenerPids(8799, { platform: "win32", exec: fake({ status: 0, stdout: "  TCP    127.0.0.1:8799    0.0.0.0:0    LISTENING    4242\n" }) });
  assert.deepEqual([seen.state, seen.pids], ["occupied", [4242]]);
  assert.equal(runBounded("x", [], { exec: fake({ status: 0, stdout: "Access denied" }) }).ok, false);   // exit 0 with an access-denied text is not a success
});

test("a termination that fails is reported as a failure, never assumed", () => {
  let alive = true;
  const r = terminateOwned(1234, { platform: "win32", exec: fake({ status: 1, stderr: "ERROR: Access is denied." }), alive: () => alive, settleMs: 0, sleep: () => {} });
  assert.equal(r.ok, false);
  assert.match(r.detail, /still alive/);
  const ok = terminateOwned(1234, { platform: "win32", exec: fake({ status: 0 }), alive: () => { const a = alive; alive = false; return a; }, settleMs: 0, sleep: () => {} });
  assert.equal(ok.ok, true);
});

test("a real process that does not end by itself is terminated and the termination is verified", async () => {
  const child = spawn(process.execPath, ["-e", "setInterval(() => {}, 1000)"], { stdio: "ignore" });
  const { isAlive } = await import("./e2e_guard.mjs");
  assert.equal(isAlive(child.pid), true);
  const r = terminateOwned(child.pid);
  assert.equal(r.ok, true, r.detail);
  assert.equal(isAlive(child.pid), false);
});

test("verdict never reports success when the ending cannot be established", () => {
  const base = { playwrightExit: 0, timedOut: false, terminationFailed: false, portAfter: "free", ownedServerAliveAtEnd: false, cleaned: [] };
  assert.deepEqual([verdict(base).exitCode, verdict(base).autonomous], [EXIT.OK, true]);
  assert.equal(verdict({ ...base, terminationFailed: true }).exitCode, EXIT.TERMINATION_FAILED);
  assert.equal(verdict({ ...base, portAfter: "occupied" }).exitCode, EXIT.RESIDUAL);
  assert.equal(verdict({ ...base, portAfter: "unknown" }).exitCode, EXIT.ENDING_UNVERIFIED);
  assert.equal(verdict({ ...base, timedOut: true, playwrightExit: null }).exitCode, EXIT.TIMEOUT);
  assert.equal(verdict({ ...base, cleaned: [{ pid: 1 }] }).exitCode, EXIT.ENDING_NOT_AUTONOMOUS);
  assert.equal(verdict({ ...base, playwrightExit: 1 }).exitCode, 1);
  assert.equal(verdict({ ...base, playwrightExit: 0, portAfter: "unknown" }).autonomous, false);
});

test("the runner refuses to start on a foreign server and leaves it alone", async () => {
  if ((await probePort(8799)) !== "free") return;                      // the real test port is in use by someone else: do not interfere
  const s = await listen(8799);
  try {
    const r = spawnSync(process.execPath, [resolve(here, "run_e2e.mjs")], { encoding: "utf-8", timeout: 60000 });
    assert.equal(r.status, EXIT.FOREIGN_PORT);
    assert.equal(await probePort(8799), "occupied");                  // still there: not touched
  } finally {
    await new Promise((res) => s.close(res));
  }
});
