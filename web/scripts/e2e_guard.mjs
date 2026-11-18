// Pure, injectable pieces of the E2E runner, so that each failure branch can be tested without a browser.
//
// Principles (see docs/agent-history/*-independent-reference-readiness/REPORT.md):
//  - the state of the port comes from a TCP connect probe, which needs no privilege: connected = occupied, ECONNREFUSED = free,
//    anything else (timeout, other error) = unknown. An inspection tool that is denied or silent is NEVER read as "free";
//  - a process is "ours" only if it wrote its own PID file during THIS run (written by the server itself) or was spawned by the
//    runner; a listener recognised only by its command text is never terminated;
//  - termination is verified (taskkill status and liveness afterwards); a failed termination is a failure, never a success;
//  - every external command is bounded by a timeout and its status, signal and error are examined.
import net from "node:net";
import { spawn, spawnSync } from "node:child_process";

export const EXIT = { OK: 0, FOREIGN_PORT: 2, ENDING_NOT_AUTONOMOUS: 3, TIMEOUT: 4, RESIDUAL: 5, TERMINATION_FAILED: 6, ENDING_UNVERIFIED: 7, FINALIZATION_OVERRAN: 8 };

/** TCP connect probe -> "occupied" | "free" | "unknown". No privilege needed. */
export function probePort(port, host = "127.0.0.1", timeoutMs = 2000, connect = net.connect) {
  return new Promise((resolve) => {
    let done = false;
    const finish = (v) => { if (!done) { done = true; try { sock.destroy(); } catch { /* ignore */ } resolve(v); } };
    const sock = connect({ port, host });
    sock.setTimeout(timeoutMs, () => finish("unknown"));
    sock.once("connect", () => finish("occupied"));
    sock.once("error", (e) => finish(e && e.code === "ECONNREFUSED" ? "free" : "unknown"));
  });
}

/** Run a command with a bound; returns a normalised result and never throws. */
export function runBounded(cmd, args, { timeoutMs = 15000, exec = spawnSync } = {}) {
  const r = exec(cmd, args, { encoding: "utf-8", timeout: timeoutMs, windowsHide: true });
  const denied = /access( is)? denied|accès refusé|permission denied|operation not permitted/i.test(`${r.stderr ?? ""}${r.stdout ?? ""}`);
  return {
    ok: !r.error && r.status === 0 && !r.signal && !denied,
    status: r.status ?? null, signal: r.signal ?? null, timedOut: !!(r.error && r.error.code === "ETIMEDOUT"), denied,
    error: r.error ? `${r.error.code ?? r.error.name}: ${r.error.message}` : null, stdout: r.stdout ?? "", stderr: r.stderr ?? "",
  };
}

/** PIDs listening on `port`, from netstat; `state` is "unknown" whenever the inspection itself failed (denied, timeout, error). */
export function listenerPids(port, { platform = process.platform, exec } = {}) {
  const r = platform === "win32" ? runBounded("netstat", ["-ano", "-p", "tcp"], { exec }) : runBounded("ss", ["-ltnp"], { exec });
  if (!r.ok) return { state: "unknown", pids: [], detail: r.error ?? (r.denied ? "access denied" : `exit ${r.status}`) };
  const pids = [];
  for (const line of r.stdout.split(/\r?\n/)) {
    if (platform === "win32") {
      const m = line.match(new RegExp(`^\\s*TCP\\s+\\S+:${port}\\s+\\S+\\s+LISTENING\\s+(\\d+)`, "i"));
      if (m) pids.push(Number(m[1]));
    } else if (new RegExp(`:${port}\\s`).test(line)) {
      const m = line.match(/pid=(\\d+)/);
      if (m) pids.push(Number(m[1]));
    }
  }
  return { state: pids.length ? "occupied" : "free", pids: [...new Set(pids)], detail: null };
}

/** Liveness of a process we own; uses signal 0 (no privilege needed for our own children). EPERM means it exists. */
export function isAlive(pid, kill = process.kill.bind(process)) {
  if (!Number.isInteger(pid) || pid <= 0) return false;
  try { kill(pid, 0); return true; } catch (e) { return e && e.code === "EPERM"; }
}

/** Terminate a process tree that THIS run proved to be its own; verify the result. */
export function terminateOwned(pid, { platform = process.platform, exec, alive = isAlive, settleMs = 1500, sleep = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms) } = {}) {
  if (!alive(pid)) return { ok: true, detail: "already gone" };
  const r = platform === "win32" ? runBounded("taskkill", ["/pid", String(pid), "/T", "/F"], { exec }) : runBounded("kill", ["-TERM", String(pid)], { exec });
  sleep(settleMs);
  const stillAlive = alive(pid);
  return { ok: !stillAlive, detail: stillAlive ? `still alive after the termination command (ok=${r.ok}, status=${r.status}, denied=${r.denied}, error=${r.error})` : "terminated and verified" };
}

/** Final verdict from observed facts; never reports success when the ending cannot be established. */
export function verdict(f) {
  const notes = [];
  if (f.timedOut) { notes.push("playwright did not finish within the bound"); }
  if (f.finalizationOverran) return { exitCode: EXIT.FINALIZATION_OVERRAN, status: "finalization_overran", autonomous: false, notes: [...notes, "the final checks did not finish within their bound: no guarantee of a clean ending"] };
  if (f.terminationFailed) return { exitCode: EXIT.TERMINATION_FAILED, status: "termination_failed", autonomous: false, notes: [...notes, "an owned process could not be stopped: no guarantee of a clean ending"] };
  if (f.portAfter === "occupied") return { exitCode: EXIT.RESIDUAL, status: "port_still_occupied", autonomous: false, notes: [...notes, "the test port is still occupied; the listener is not proven to be ours and was left alone"] };
  if (f.timedOut) return { exitCode: EXIT.TIMEOUT, status: "timeout", autonomous: false, notes };
  if (f.playwrightExit !== 0) return { exitCode: f.playwrightExit ?? 1, status: "tests_failed", autonomous: false, notes };
  if (f.ownedServerAliveAtEnd || (f.cleaned && f.cleaned.length)) return { exitCode: EXIT.ENDING_NOT_AUTONOMOUS, status: "passed_with_cleanup", autonomous: false, notes: [...notes, "the tests passed but an owned server had to be stopped by the runner"] };
  if (f.portAfter === "unknown") return { exitCode: EXIT.ENDING_UNVERIFIED, status: "passed_port_unverified", autonomous: false, notes: [...notes, "the tests passed and our server is gone, but the port state could not be established"] };
  return { exitCode: EXIT.OK, status: "passed", autonomous: true, notes };
}


/** Start the command the runner supervises. `exited` resolves ONCE, with the exit code, or with the spawn error; it is only one of the
 *  signals the orchestration looks at (it never decides alone that the run is over). */
export function spawnChild(cmd, args, options = {}) {
  const child = spawn(cmd, args, options);
  const exited = new Promise((resolve) => {
    child.once("exit", (code, signal) => resolve({ code, signal, error: null }));
    child.once("error", (error) => resolve({ code: null, signal: null, error: `${error.code ?? error.name}: ${error.message}` }));
  });
  return { pid: child.pid, exited, release: () => { try { child.unref(); } catch { /* ignore */ } } };
}

const waitFor = (promise, ms) => new Promise((resolve) => {
  const t = setTimeout(() => resolve({ timedOut: true }), ms);
  promise.then((v) => { clearTimeout(t); resolve({ timedOut: false, value: v }); }, () => { clearTimeout(t); resolve({ timedOut: false, value: undefined }); });
});

/** The whole supervision, with every external effect injectable. It ALWAYS returns within a bound that does not depend on the
 *  supervised process exiting or on any termination succeeding:
 *    wait (exit event OR timeout) -> terminate what we spawned on timeout -> bounded grace -> final checks (own processes, port) -> verdict.
 *  Ownership: a pid is ours only if it is the child the runner spawned, or if it comes from a record written during THIS run
 *  (started_utc not older than the start of this run). Anything else is reported and never touched. */
export async function orchestrate(o) {
  const { start, readRecords, writeReport, probe, listeners, alive = isAlive, terminate = terminateOwned, now = () => Date.now(),
    timeoutMs, graceMs = 10000, finalizeBudgetMs = 60000, port, portRetries = 8, portRetryMs = 500 } = o;
  const t0 = now();
  const log = { started_utc: new Date(t0).toISOString(), port, timeout_ms: timeoutMs, grace_ms: graceMs };
  log.port_before = await probe(port);
  const handle = start();
  let exitInfo = null;
  handle.exited.then((i) => { exitInfo = i; });
  let timedOut = false;
  let terminationFailed = false;
  const actions = [];
  const w = await waitFor(handle.exited, timeoutMs);
  if (w.timedOut) {
    timedOut = true;
    const r = terminate(handle.pid);
    actions.push({ pid: handle.pid, why: "timeout: the supervised process did not end", ...r });
    if (!r.ok) terminationFailed = true;
    await waitFor(handle.exited, graceMs);                          // bounded: the exit event may never come
  }
  const finalize = async () => {
    const floor = Math.floor(t0 / 1000) * 1000;                     // the records carry second-resolution timestamps
    const owned = new Map(), rejected = [];
    owned.set(handle.pid, "spawned by the runner");
    for (const rec of readRecords()) {
      if (!Number.isInteger(rec.pid) || rec.pid <= 0) continue;
      const started = Date.parse(rec.started_utc ?? "");
      if (Number.isFinite(started) && started >= floor) owned.set(rec.pid, rec.role ?? "record written during this run");
      else rejected.push({ pid: rec.pid, role: rec.role, reason: "no record written during this run (stale or without a start time): not ours, not touched" });
    }
    const aliveAtEnd = [...owned.keys()].filter((p) => alive(p));
    for (const pid of aliveAtEnd) {
      if (actions.some((a) => a.pid === pid && !a.ok)) continue;    // a refused termination is not asked twice
      const r = terminate(pid);
      actions.push({ pid, why: `still alive when the run ended (${owned.get(pid)})`, ...r });
      if (!r.ok) terminationFailed = true;
    }
    const survivors = [...owned.keys()].filter((p) => alive(p));
    if (survivors.length) terminationFailed = true;
    let after = await probe(port);
    for (let i = 0; i < portRetries && after === "occupied"; i++) { await new Promise((r) => setTimeout(r, portRetryMs)); after = await probe(port); }
    const who = after === "occupied" ? listeners(port) : { state: "n/a", pids: [] };
    return { owned: [...owned.entries()].map(([pid, role]) => ({ pid, role })), rejected, aliveAtEnd, survivors, after, who };
  };
  const f = await waitFor(finalize(), finalizeBudgetMs);
  const fin = f.timedOut ? { owned: [], rejected: [], aliveAtEnd: [], survivors: [...(handle.pid ? [handle.pid] : [])].filter((p) => alive(p)), after: "unknown", who: { state: "unknown", pids: [] } } : f.value;
  const cleaned = actions.filter((a) => a.ok && a.why.startsWith("still alive when the run ended"));
  const v = verdict({ playwrightExit: exitInfo ? exitInfo.code : null, timedOut, terminationFailed: terminationFailed || fin.survivors.length > 0, portAfter: fin.after,
                      ownedServerAliveAtEnd: false, cleaned, finalizationOverran: f.timedOut });
  const result = { ...log, ended_utc: new Date(now()).toISOString(), duration_s: Math.round((now() - t0) / 1000), playwright_exit_code: exitInfo ? exitInfo.code : null,
                   playwright_exit_seen: !!exitInfo, spawn_error: exitInfo?.error ?? null, timed_out: timedOut, owned: fin.owned, ownership_rejected: fin.rejected,
                   owned_alive_when_playwright_ended: fin.aliveAtEnd, termination_actions: actions, owned_survivors: fin.survivors, port_after: fin.after,
                   listener_pids_after: fin.who.pids, listener_inspection: fin.who.state, finalization_overran: f.timedOut, ...v, exit_code: v.exitCode };
  if (fin.survivors.length) result.notes = [...(result.notes ?? []), `owned process(es) still alive: ${fin.survivors.join(", ")} (not reported as cleaned; foreign processes are never touched)`];
  try { writeReport(result); } catch (e) { result.report_error = String(e); }
  return result;
}
