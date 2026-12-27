// Run against a local test server with the production build mounted.
import { JSDOM } from "jsdom";
const origin = "http://127.0.0.1:" + (process.env.SIGNET_PORT || 8000);
const request = globalThis.fetch;
const html = await (await request(origin)).text();
const dom = new JSDOM(html, { url: origin });
globalThis.window = dom.window;
globalThis.document = window.document;
globalThis.MutationObserver = window.MutationObserver;
globalThis.fetch = (path, options) => request(new URL(path, origin), options);
await import("./dist" + document.querySelector("script").getAttribute("src"));
async function waitFor(test, label) {
  for (let i = 0; i < 400; i++) {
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
    () => document.querySelectorAll("tbody tr").length === 5,
    "registry",
  );
  await click("Edit brief", "Study brief");
  await click("Load graph theory", "Use this brief");
  await click("Use this brief", "Graph theory");
  await click("Run 3-agent task", "Verified quiz · Graph theory");
  await click("Verify original", "7 signatures verified");
  await click("Change one answer", "ARTIFACT_CHANGED");
  await click("Impersonation", "REPLAY_DETECTED");
  await click("Fake reviews", "MISSING_VALID_RECEIPT");
  await click("Bad work", "FABRICATED_CITATION");
  await click("Attack lab", "Simulation settings");
  await click("Scope escalation", "LEASE_DENIED");
  await click("Agents", "Registered agents");
  await click("ScoutAgent", "Trust history");
  await click("Close", "Agent registry");
  await click("Audit trail", "Verify chain");
  await click("Verify chain", '"valid": true');
  await click("Judge Mode", "Live walkthrough");
  document.querySelector(".judge input").click();
  await click("Start walkthrough", "Save report");
  if (
    !document.querySelector(".scene pre")?.textContent.includes('"valid": true')
  )
    throw Error("Missing checkpoint");
} finally {
  window.close();
}
