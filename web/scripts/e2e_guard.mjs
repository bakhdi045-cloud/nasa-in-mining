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
import { spawnSync } from "node:child_process";

export const EXIT = { OK: 0, FOREIGN_PORT: 2, ENDING_NOT_AUTONOMOUS: 3, TIMEOUT: 4, RESIDUAL: 5, TERMINATION_FAILED: 6, ENDING_UNVERIFIED: 7 };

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
  if (f.terminationFailed) return { exitCode: EXIT.TERMINATION_FAILED, status: "termination_failed", autonomous: false, notes: [...notes, "an owned process could not be stopped: no guarantee of a clean ending"] };
  if (f.portAfter === "occupied") return { exitCode: EXIT.RESIDUAL, status: "port_still_occupied", autonomous: false, notes: [...notes, "the test port is still occupied; the listener is not proven to be ours and was left alone"] };
  if (f.timedOut) return { exitCode: EXIT.TIMEOUT, status: "timeout", autonomous: false, notes };
  if (f.playwrightExit !== 0) return { exitCode: f.playwrightExit ?? 1, status: "tests_failed", autonomous: false, notes };
  if (f.ownedServerAliveAtEnd || (f.cleaned && f.cleaned.length)) return { exitCode: EXIT.ENDING_NOT_AUTONOMOUS, status: "passed_with_cleanup", autonomous: false, notes: [...notes, "the tests passed but an owned server had to be stopped by the runner"] };
  if (f.portAfter === "unknown") return { exitCode: EXIT.ENDING_UNVERIFIED, status: "passed_port_unverified", autonomous: false, notes: [...notes, "the tests passed and our server is gone, but the port state could not be established"] };
  return { exitCode: EXIT.OK, status: "passed", autonomous: true, notes };
}
