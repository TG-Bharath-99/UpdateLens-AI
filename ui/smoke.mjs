import { JSDOM } from "jsdom";
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";
const base = "http://127.0.0.1:" + (process.argv[2] || 8765);
const index = await (await fetch(base)).text();
const dom = new JSDOM(index, { url: base, pretendToBeVisual: true });
for (const k of [
  "MutationObserver",
  "window",
  "document",
  "localStorage",
  "HTMLElement",
  "Element",
  "SVGElement",
  "getComputedStyle",
  "requestAnimationFrame",
  "cancelAnimationFrame",
])
  globalThis[k] = dom.window[k];
globalThis.ResizeObserver = class {
  observe() {}
  disconnect() {}
  unobserve() {}
};
const real = fetch;
globalThis.fetch = (path, options) => real(new URL(path, base), options);
const report = async () => (await fetch("/api/report")).json();
const count = (await report()).rows.length;
await import("./dist" + document.querySelector("script").getAttribute("src"));
const click = async (label) => {
  const btn = [...document.querySelectorAll("button")].find((b) =>
    b.textContent.includes(label),
  );
  assert.ok(btn, label);
  btn.click();
  await sleep(350);
};
await sleep(900);
if (process.argv[3] === "fixture" && process.argv[2] === "8787") {
  const waitFor = async (text) => {
    for (let i = 0; i < 120; i++) {
      if (document.body.textContent.includes(text)) return;
      await sleep(200);
    }
    throw Error("Missing " + text + " in fixture: " + document.body.textContent.slice(-600));
  };
  await click("Available Updates");
  await waitFor("Synthetic test offer");
  await click("Capture pre-update snapshot");
  await waitFor("Capture post-update snapshot");
  await click("Capture post-update snapshot");
  await waitFor("Update impact report");
  assert.match(document.body.textContent, /Synthetic test offer/);
  assert.match(document.body.textContent, /Inconclusive/);
  console.log(
    "Synthetic pre, backend restart, installation and post report passed",
  );
  process.exit(0);
}
await click("Take snapshot");
for (let i = 0; i < 65 && (await report()).rows.length <= count; i++)
  await sleep(1000);
assert.ok((await report()).rows.length > count);
await sleep(2500);
assert.match(document.body.textContent, /CPU usage/);
await click("Available Updates");
assert.match(document.body.textContent, /Last successful scan/);
if ((await report()).scan.items.length)
  assert.match(document.body.textContent, /operational risk/);
await click("Snapshot Comparison");
await click("Last two snapshots");
assert.match(document.body.textContent, /Update impact report/);
assert.match(document.body.textContent, /Driver version changes/);
for (const link of document.querySelectorAll("a")) {
  const output = await fetch(link.href);
  assert.ok(output.ok);
  assert.match(await output.text(), /Relative|relative/);
}
const dates = document.querySelectorAll("select");
assert.equal(dates.length, 2);
dates[0].value = dates[1].value;
dates[0].dispatchEvent(new window.Event("change", { bubbles: true }));
await sleep(200);
assert.match(document.body.textContent, /Choose an earlier/);
await click("Last two snapshots");
assert.match(document.body.textContent, /Update impact report/);
await click("Update History");
assert.match(document.body.textContent, /Detected changes/);
await click("ML Insights");
assert.match(document.body.textContent, /ISOLATION FOREST/);
await click("Settings");
await click("Dark mode");
assert.equal(localStorage.theme, "dark");
for (const a of document.querySelectorAll("a")) {
  const response = await fetch(a.href);
  assert.ok(response.ok);
  assert.match(await response.text(), /cpu/);
}
assert.equal(document.querySelectorAll("a").length, 2);
console.log("React capture, navigation, theme and exports passed");
process.exit(0);
