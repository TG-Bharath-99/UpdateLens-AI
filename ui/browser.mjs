import { chromium } from "playwright";
import assert from "node:assert/strict";

const port = process.argv[2] || "8765";
assert.ok(["8765", "8766"].includes(port));
const url = "http://127.0.0.1:" + port;
const browser = await chromium.launch({ channel: "msedge" });
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
  });
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(url);
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByText("CPU usage").waitFor({ timeout: 90000 });
  await page.getByLabel("History length").selectOption("24");
  await page.locator(".recharts-surface").first().waitFor();
  const previous = (await (await page.request.get(url + "/api/report")).json())
    .rows.length;
  await click("Take snapshot");
  await page.waitForFunction(
    async (n) => {
      const report = await (await fetch("/api/report")).json();
      return !report.pending && report.rows.length > n;
    },
    previous,
    { polling: 1500, timeout: 90000 },
  );
  await click("Available Updates");
  await page.getByText(/Last successful scan/).waitFor();
  await click("Snapshot Comparison");
  await click("Last two snapshots");
  await page.getByText("Update impact report").waitFor();
  await page.locator(".recharts-bar").first().waitFor();
  await click("Update History");
  await page.getByLabel("Change type").selectOption("Driver");
  await page.locator("summary").click();
  await page.getByLabel("Change type").selectOption("All");
  if (await page.locator(".event").count())
    await page.locator(".event").first().click();
  await click("ML Insights");
  await page.getByText("ISOLATION FOREST").waitFor();
  await click("Settings");
  await click("Dark mode");
  for (const name of ["JSON", "CSV"]) {
    const pending = page.waitForEvent("download");
    await page.getByRole("link", { name }).click();
    const download = await pending;
    assert.equal(await download.failure(), null);
    await download.delete();
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await click("Overview");
  await page.getByText("Performance history").waitFor();
  assert.ok(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  assert.deepEqual(errors, []);
  console.log("Edge dashboard checks passed");
} finally {
  await browser.close();
}
