// Launcher used by Playwright's webServer. On Windows the virtualenv `python.exe` is a trampoline that starts the real
// interpreter as a child: stopping only the trampoline left the server running and the test run never exited.
// This launcher owns the child with no shared pipes, records its own pid and its child's pid (E2E_LAUNCHER_FILE, read by
// scripts/run_e2e.mjs to know which processes are the test's own) and removes the process tree when it is stopped, reporting
// a failure of the termination command instead of ignoring it.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const [command, ...args] = process.argv.slice(2);
const child = spawn(command, args, { stdio: "ignore", windowsHide: true });
if (process.env.E2E_LAUNCHER_FILE) {
  mkdirSync(dirname(process.env.E2E_LAUNCHER_FILE), { recursive: true });
  writeFileSync(process.env.E2E_LAUNCHER_FILE, JSON.stringify({ launcher_pid: process.pid, child_pid: child.pid, started_utc: new Date().toISOString() }));
}
let stopping = false;

function stop() {
  if (stopping) return;
  stopping = true;
  try {
    const r = process.platform === "win32"
      ? spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore", timeout: 15000, windowsHide: true })
      : spawnSync("kill", ["-TERM", String(child.pid)], { stdio: "ignore", timeout: 15000 });
    if (r.error || r.status !== 0) console.error(`serve.mjs: terminating pid ${child.pid} failed (status ${r.status}, ${r.error ?? "no error object"}); the runner will verify and report`);
  } catch (e) {
    console.error(`serve.mjs: terminating pid ${child.pid} raised ${e}`);
  }
}

for (const sig of ["SIGINT", "SIGTERM", "SIGBREAK", "SIGHUP"]) process.on(sig, () => { stop(); process.exit(0); });
process.on("exit", stop);
child.on("exit", (code) => process.exit(code ?? 0));
