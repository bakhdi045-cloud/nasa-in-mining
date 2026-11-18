// Targeted checks of the E2E runner's failure branches (foreign port, denied inspection, failing termination, a test process that
// does not end). Run: npm run test:launcher
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import net from "node:net";
import { tmpdir } from "node:os";
import { dirname, resolve } from "node:path";
import { after, test } from "node:test";
import { fileURLToPath } from "node:url";
import { EXIT, isAlive, listenerPids, orchestrate, probePort, runBounded, spawnChild, terminateOwned, verdict } from "./e2e_guard.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const listen = (port = 0) => new Promise((res) => { const s = net.createServer(); s.listen(port, "127.0.0.1", () => res(s)); });
// Every stand-in process the tests start: it carries its own dead-man timer (so it ends by itself even if the environment refuses its
// termination), is unreferenced (it can never hold the test run open) and is removed after the tests, assertion failures included.
const persistent = (deadmanMs = 25000) => ["-e", `setTimeout(() => process.exit(0), ${deadmanMs}); setInterval(() => {}, 1000)`];
const started = [];
const startPersistent = (extra = {}) => {
  const c = spawn(process.execPath, persistent(), { stdio: "ignore", ...extra });
  c.unref();
  started.push(c.pid);
  return c;
};
after(() => { for (const pid of started) { if (isAlive(pid)) terminateOwned(pid); } });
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

test("a real process that does not end by itself is terminated and the termination is verified", () => {
  const child = startPersistent();
  try {
    assert.equal(isAlive(child.pid), true);
    const r = terminateOwned(child.pid);
    assert.equal(r.ok, true, r.detail);
    assert.equal(isAlive(child.pid), false);
  } finally {
    if (isAlive(child.pid)) terminateOwned(child.pid);                        // never leave it alive after a failed assertion
  }
});

const orch = (over = {}) => {
  const reports = [];
  const base = {
    port: 8799, timeoutMs: 300, graceMs: 300, finalizeBudgetMs: 3000, portRetries: 0,
    probe: async () => "free", listeners: () => ({ state: "n/a", pids: [] }), readRecords: () => [], writeReport: (r) => reports.push(r),
    start: () => ({ pid: 0, exited: Promise.resolve({ code: 0, signal: null, error: null }), release() {} }),
  };
  return { reports, run: () => orchestrate({ ...base, ...over }) };
};
const refuse = (pid) => ({ ok: !isAlive(pid), detail: "termination refused by the environment (simulated)" });

test("orchestration: a normal run that ends by itself is autonomous", async () => {
  const { run, reports } = orch();
  const r = await run();
  assert.deepEqual([r.exit_code, r.autonomous, r.status], [EXIT.OK, true, "passed"]);
  assert.equal(reports.length, 1);
});

test("orchestration: failed tests keep Playwright's code", async () => {
  const r = await orch({ start: () => ({ pid: 0, exited: Promise.resolve({ code: 1, signal: null, error: null }), release() {} }) }).run();
  assert.deepEqual([r.exit_code, r.status], [1, "tests_failed"]);
});

test("orchestration: a persistent supervised process whose termination is REFUSED still ends the runner, with code 6, the survivor and the port state", async () => {
  const t0 = Date.now();
  let survivor = null;
  try {
    const { run, reports } = orch({ start: () => spawnChild(process.execPath, persistent(), { stdio: "ignore" }), terminate: refuse });
    const r = await run();
    survivor = r.owned_survivors[0];
    if (survivor) started.push(survivor);                                              // removed by the cleanup below
    assert.ok(Date.now() - t0 < 8000, "the runner must return within its bounds, not when the child ends");
    assert.equal(r.exit_code, EXIT.TERMINATION_FAILED);
    assert.equal(r.status, "termination_failed");
    assert.equal(r.timed_out, true);
    assert.equal(r.autonomous, false);
    assert.equal(r.playwright_exit_seen, false);
    assert.equal(r.owned_survivors.length, 1);
    assert.equal(isAlive(survivor), true);                                             // the report says what is true
    assert.equal(r.port_after, "free");
    assert.ok(r.termination_actions.every((a) => a.ok === false));
    assert.equal(reports.length, 1);
    assert.match((r.notes ?? []).join(" "), /still alive/);
  } finally {
    if (survivor && isAlive(survivor)) terminateOwned(survivor);
    if (survivor) assert.equal(isAlive(survivor), false);
  }
});

test("orchestration: a timeout whose termination works is a timeout (4), verified", async () => {
  const { run } = orch({ start: () => spawnChild(process.execPath, persistent(), { stdio: "ignore" }) });
  const r = await run();
  assert.deepEqual([r.exit_code, r.status, r.owned_survivors.length], [EXIT.TIMEOUT, "timeout", 0]);
});

test("orchestration: an owned server left alive after passing tests is stopped and not called autonomous; a refused stop is code 6", async () => {
  for (const refused of [false, true]) {
    const server = startPersistent();
    try {
      const rec = [{ pid: server.pid, started_utc: new Date().toISOString(), role: "server" }];
      const r = await orch({ readRecords: () => rec, terminate: refused ? refuse : terminateOwned }).run();
      if (refused) assert.deepEqual([r.exit_code, r.owned_survivors], [EXIT.TERMINATION_FAILED, [server.pid]]);
      else assert.deepEqual([r.exit_code, r.status, isAlive(server.pid)], [EXIT.ENDING_NOT_AUTONOMOUS, "passed_with_cleanup", false]);
    } finally {
      if (isAlive(server.pid)) terminateOwned(server.pid);
    }
  }
});

test("orchestration: a record older than this run, or without a start time, is never terminated", async () => {
  const stranger = startPersistent();
  try {
    const calls = [];
    const stale = [{ pid: stranger.pid, started_utc: "2020-01-01T00:00:00Z", role: "stale" }, { pid: stranger.pid, role: "no time" }];
    const r = await orch({ readRecords: () => stale, terminate: (pid) => { calls.push(pid); return { ok: true, detail: "x" }; } }).run();
    assert.deepEqual(calls, []);
    assert.equal(r.ownership_rejected.length, 2);
    assert.equal(isAlive(stranger.pid), true);
    assert.equal(r.exit_code, EXIT.OK);
  } finally {
    if (isAlive(stranger.pid)) terminateOwned(stranger.pid);
  }
});

test("orchestration: final checks that never finish are cut at their bound (code 8), the runner does not hang", async () => {
  const t0 = Date.now();
  let n = 0;
  const probe = () => (n++ === 0 ? Promise.resolve("free") : new Promise(() => {}));
  const r = await orch({ finalizeBudgetMs: 300, probe }).run();
  assert.ok(Date.now() - t0 < 4000);
  assert.deepEqual([r.exit_code, r.finalization_overran, r.port_after], [EXIT.FINALIZATION_OVERRAN, true, "unknown"]);
});

test("the real runner process, with a persistent child and refused terminations, ends by itself with code 6 and a report", async () => {
  if ((await probePort(8799)) === "occupied") return;                                  // the real test port belongs to someone else
  const dir = mkdtempSync(resolve(tmpdir(), "e2e-runner-"));
  const t0 = Date.now();
  let reportedPid = null;
  try {
    const r = spawnSync(process.execPath, [resolve(here, "run_e2e.mjs")], {
      encoding: "utf-8", timeout: 45000,
      env: { ...process.env, E2E_RESULTS_DIR: dir, E2E_TIMEOUT_MS: "500", E2E_GRACE_MS: "500", E2E_RUNNER_REFUSE_TERMINATION: "1", E2E_RUNNER_CMD: JSON.stringify([process.execPath, ...persistent()]) },
    });
    const rep = JSON.parse(readFileSync(resolve(dir, "e2e-teardown.json"), "utf-8"));
    reportedPid = rep.owned_survivors?.[0] ?? null;
    if (reportedPid) started.push(reportedPid);
    assert.equal(r.status, EXIT.TERMINATION_FAILED, `${r.stdout}\n${r.stderr}`);
    assert.ok(Date.now() - t0 < 30000);
    assert.deepEqual([rep.status, rep.exit_code, rep.timed_out, rep.port_after], ["termination_failed", EXIT.TERMINATION_FAILED, true, "free"]);
    assert.equal(rep.owned_survivors.length, 1);
    // the report states what was true when it was written (alive). On Windows libuv puts children in a kill-on-close job object, so
    // the survivor may disappear once the runner process has exited: the test does not assert on it afterwards.
  } finally {
    if (reportedPid && isAlive(reportedPid)) terminateOwned(reportedPid);
    rmSync(dir, { recursive: true, force: true });
  }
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
  const dir = mkdtempSync(resolve(tmpdir(), "e2e-runner-"));
  try {
    const r = spawnSync(process.execPath, [resolve(here, "run_e2e.mjs")], { encoding: "utf-8", timeout: 60000, env: { ...process.env, E2E_RESULTS_DIR: dir } });
    assert.equal(r.status, EXIT.FOREIGN_PORT);
    assert.equal(await probePort(8799), "occupied");                  // still there: not touched
  } finally {
    await new Promise((res) => s.close(res));
    rmSync(dir, { recursive: true, force: true });
  }
});
