// Runs the Playwright journeys against the real local API and guarantees a bounded, verifiable ending.
//
// Why: on Windows the virtualenv python is a trampoline; the review of 2026-11-16 saw all assertions pass and the run then hang
// with a server still listening. This wrapper
//   1. refuses to start if the test port is already in use (it never touches a foreign process);
//   2. runs `playwright test` with a hard timeout, in its own process tree;
//   3. after the end (normal, failed or timed out) looks for listeners on the test port whose command line is OUR server
//      (nasa_in_mining ... serve ... --port <port>) and removes only those trees, recording that it had to;
//   4. exits 0 only if Playwright itself exited 0 on its own AND nothing was left to clean AND the port is free.
//      Exit 3 = tests passed but the ending was not autonomous (a server had to be cleaned); 4 = timeout; 5 = port not freed.
import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const PORT = 8799;
const TIMEOUT_MS = Number(process.env.E2E_TIMEOUT_MS ?? 15 * 60 * 1000);
const win = process.platform === "win32";

function listeners() {
  // [{pid, cmd}] of processes listening on PORT, with their command line
  if (win) {
    const ps = `Get-NetTCPConnection -LocalPort ${PORT} -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($_.OwningProcess)"; "$($_.OwningProcess)|$($p.CommandLine)" }`;
    const r = spawnSync("powershell.exe", ["-NoProfile", "-Command", ps], { encoding: "utf-8" });
    return (r.stdout || "").split(/\r?\n/).filter(Boolean).map((l) => ({ pid: Number(l.split("|")[0]), cmd: l.slice(l.indexOf("|") + 1) }));
  }
  const r = spawnSync("sh", ["-c", `lsof -t -iTCP:${PORT} -sTCP:LISTEN 2>/dev/null | xargs -r -I{} sh -c 'echo "{}|$(ps -o args= -p {})"'`], { encoding: "utf-8" });
  return (r.stdout || "").split("\n").filter(Boolean).map((l) => ({ pid: Number(l.split("|")[0]), cmd: l.slice(l.indexOf("|") + 1) }));
}

function killTree(pid) {
  if (win) spawnSync("taskkill", ["/pid", String(pid), "/T", "/F"], { stdio: "ignore" });
  else spawnSync("kill", ["-TERM", String(pid)], { stdio: "ignore" });
}

const ours = (cmd) => /nasa_in_mining/.test(cmd) && /serve/.test(cmd) && new RegExp(`--port\\s+${PORT}`).test(cmd);

const before = listeners();
if (before.length) {
  console.error(`run_e2e: port ${PORT} is already in use by ${before.map((l) => `${l.pid} (${l.cmd.slice(0, 80)})`).join(", ")}; not touching it.`);
  process.exit(2);
}

const require = createRequire(import.meta.url);
const cli = require.resolve("@playwright/test/cli");
const started = Date.now();
const child = spawn(process.execPath, [cli, "test", ...process.argv.slice(2)], { cwd: web, stdio: "inherit", env: process.env });
let timedOut = false;
const timer = setTimeout(() => { timedOut = true; killTree(child.pid); }, TIMEOUT_MS);

child.on("exit", (code, signal) => {
  clearTimeout(timer);
  const seconds = Math.round((Date.now() - started) / 1000);
  const left = listeners();
  const cleaned = [];
  for (const l of left) {
    if (ours(l.cmd)) { killTree(l.pid); cleaned.push(l.pid); }
  }
  // give the OS a moment, then verify
  const deadline = Date.now() + 10000;
  let still = listeners();
  while (still.length && Date.now() < deadline) { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 250); still = listeners(); }
  const result = {
    playwright_exit_code: code, signal, timed_out: timedOut, duration_s: seconds, residual_servers_cleaned: cleaned,
    residual_listeners_after: still.map((l) => ({ pid: l.pid })), autonomous_exit: !timedOut && code !== null && cleaned.length === 0 && still.length === 0,
  };
  mkdirSync(resolve(web, "test-results"), { recursive: true });
  writeFileSync(resolve(web, "test-results", "e2e-teardown.json"), JSON.stringify(result, null, 1), { flag: "w" });
  console.log("run_e2e:", JSON.stringify(result));
  if (timedOut) process.exit(4);
  if (still.length) process.exit(5);
  if (code !== 0) process.exit(code ?? 1);
  process.exit(cleaned.length ? 3 : 0);
});
