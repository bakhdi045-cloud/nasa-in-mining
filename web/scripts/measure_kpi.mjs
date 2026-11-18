// Diagnostic of the "historical KPI not visible within 5 s" failure seen on 2026-11-18 under a concurrent scientific recomputation.
// Measures, from the real API and built interface, the time from navigation to the visible KPI of the v2 case view, idle and with
// every CPU core kept busy (what a concurrent recomputation does). Run: node scripts/measure_kpi.mjs [runs]
import { spawn } from "node:child_process";
import os from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "@playwright/test";
import { probePort, terminateOwned } from "./e2e_guard.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const web = resolve(here, "..");
const PORT = 8798;
const RUNS = Number(process.argv[2] ?? 6);
if ((await probePort(PORT)) !== "free") { console.error(`port ${PORT} not free`); process.exit(2); }
const py = resolve(web, "..", ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const server = spawn(py, ["-m", "nasa_in_mining", "serve", "--cases", resolve(web, "..", "cases"), "--web", resolve(web, "dist"), "--port", String(PORT), "--pid-file", resolve(web, "test-results", "kpi-server.json")], { stdio: "ignore", windowsHide: true });
const deadline = Date.now() + 60000;
while ((await probePort(PORT)) !== "occupied") { if (Date.now() > deadline) { terminateOwned(server.pid); process.exit(3); } await new Promise((r) => setTimeout(r, 300)); }

async function once(browser, viewport) {
  const ctx = await browser.newContext({ viewport });
  const page = await ctx.newPage();
  const t0 = Date.now();
  await page.goto(`http://127.0.0.1:${PORT}/?lang=fr&view=case`);
  await page.locator(".kpi--lead .value__num").waitFor({ state: "visible", timeout: 60000 });
  const ms = Date.now() - t0;
  await ctx.close();
  return ms;
}
const stats = (a) => ({ n: a.length, min: Math.min(...a), median: [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)], max: Math.max(...a), all: a });
const out = { cores: os.cpus().length, runs: RUNS };
const browser = await chromium.launch();
try {
  out.idle_desktop = stats(await Promise.all([...Array(RUNS)].map(() => 0)).then(async () => { const r = []; for (let i = 0; i < RUNS; i++) r.push(await once(browser, { width: 1440, height: 900 })); return r; }));
  const burners = [...Array(os.cpus().length)].map(() => spawn(process.execPath, ["-e", "for(;;){}"], { stdio: "ignore" }));
  try {
    const r = [];
    for (let i = 0; i < RUNS; i++) r.push(await once(browser, { width: 1440, height: 900 }));
    out.loaded_desktop = stats(r);
  } finally { burners.forEach((b) => terminateOwned(b.pid)); }
} finally {
  await browser.close();
  out.server_termination = terminateOwned(server.pid);
}
console.log(JSON.stringify(out, null, 1));
