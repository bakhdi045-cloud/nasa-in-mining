const { chromium } = require(process.cwd() + "/web/node_modules/playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto("http://127.0.0.1:8000/resultats");
    await page.getByRole("link", {name:"Ouvrir « Comparateur optique de Benguerir »"}).click();
    await page.locator("#mesures .opt-number").waitFor();
    assert.equal(new URL(page.url()).pathname, "/optique");
    assert.match(await page.locator("#mesures .opt-number").innerText(), /53,38/);
    const image = page.locator("#start");
    await image.evaluate(el => el.decode());
    const box = await image.boundingBox();
    const viewport = await page.locator(".opt-viewport").boundingBox();
    assert.ok(box.width > 200 && box.height > 200 && box.width <= viewport.width + 1 && box.height <= viewport.height + 1);
    await page.getByLabel("Afficher les 32 acquisitions").check();
    assert.equal(await page.locator("#acquisitions tbody tr").count(), 32);
    assert.equal(await page.locator("#period option").count(), 9);
    assert.deepEqual(errors, []);
    console.log(page.url(), "9 périodes, 32 acquisitions, carte rendue", Math.round(box.width), "×", Math.round(box.height));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
