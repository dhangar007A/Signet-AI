// Run against a local test server with the production build mounted.
import { JSDOM } from "jsdom";
const origin = "http://127.0.0.1:8000";
const request = globalThis.fetch;
const html = await (await request(origin)).text();
const dom = new JSDOM(html, { url: origin });
globalThis.window = dom.window;
globalThis.document = window.document;
globalThis.MutationObserver = window.MutationObserver;
globalThis.fetch = (path, options) => request(new URL(path, origin), options);
await import("./dist" + document.querySelector("script").getAttribute("src"));
async function waitFor(test, label) {
  for (let i = 0; i < 140; i++) {
    await new Promise((resolve) => setTimeout(resolve, 100));
    if (test()) return;
  }
  throw Error("Timed out waiting for " + label);
}
async function click(label, expected) {
  const find = () =>
    [...document.querySelectorAll("button")].find(
      (b) => b.textContent.includes(label) && !b.disabled,
    );
  await waitFor(find, label);
  find().click();
  await waitFor(() => document.body.textContent.includes(expected), expected);
  console.log(label, "OK");
}
try {
  await waitFor(
    () => document.querySelectorAll("tbody tr").length === 4,
    "registry",
  );
  await click("Run 3-agent task", "Verified quiz");
  await click("Impersonation", "REPLAY_DETECTED");
  await click("Fake reviews", "MISSING_VALID_RECEIPT");
  await click("Bad work", "FABRICATED_CITATION");
  await click("Audit trail", "Verify chain");
  await click("Verify chain", '"valid": true');
} finally {
  window.close();
}
