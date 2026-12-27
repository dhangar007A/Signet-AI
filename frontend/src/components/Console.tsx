import {
  Activity,
  ShieldCheck,
  MessagesSquare,
  FileCheck2,
  Users,
} from "lucide-react";
import { Entry, State } from "../api";
import { Details } from "./AuditLogViewer";
import "./operations.css";

export function Health({ state }: { state: State }) {
  const count = (kind: string) =>
    state.events.filter((e) => e.kind === kind).length;
  const stats = [
    [
      Users,
      "Active agents",
      state.agents.filter((a) => a.status === "active").length +
        "/" +
        state.agents.length,
    ],
    [FileCheck2, "Verified packets", count("Task completed")],
    [ShieldCheck, "Signed receipts", count("Bilateral receipt")],
    [Activity, "Lab simulations", count("Attack lab")],
  ] as const;
  return (
    <div className="healthRow">
      {stats.map(([Icon, label, n]) => (
        <div key={label}>
          <Icon size={21} />
          <div>
            <b>{n}</b>
            <p>{label}</p>
          </div>
        </div>
      ))}
    </div>
  );
}

function describe(event: Entry, labels: Record<string, string>) {
  const d = event.data,
    worker = d.worker;
  switch (event.kind) {
    case "Task started":
      return ["Operator", "Orchestrator", d.topic];
    case "Signed proposal":
      return [
        worker,
        "Orchestrator",
        "Bid for " + d.envelope.payload.subtask_id,
      ];
    case "Lease granted":
      return ["Orchestrator", worker, d.lease.allowed_scope.join(", ")];
    case "Artifact":
      return [
        worker,
        "Orchestrator",
        "Submitted " + d.submission.payload.subtask_id,
      ];
    case "Bilateral receipt":
      return [
        labels[d.receipt.requester] || "Requester",
        labels[d.receipt.worker] || "Worker",
        d.receipt.verified ? "Delivery accepted" : "Delivery rejected",
      ];
    case "Failover":
      return ["Orchestrator", "Discovery", "Retry without " + worker];
    case "Task completed":
      return ["Orchestrator", "Operator", "Signed packet ready"];
    case "Task stopped":
      return ["Orchestrator", "Operator", d.reason];
  }
}
export function Console({ events }: { events: Entry[] }) {
  const labels = Object.fromEntries(
    events
      .filter((e) => e.kind === "Registered")
      .map((e) => [e.data.did, e.data.name]),
  );
  const messages = events
    .map((e) => ({ e, message: describe(e, labels) }))
    .filter((x) => x.message)
    .slice(-24)
    .reverse();
  return (
    <section className="comms">
      <header>
        <h2>
          <MessagesSquare />
          Agent messages
        </h2>
        <span>Latest {messages.length}</span>
      </header>
      <div className="stream">
        {!messages.length && (
          <p>Run a task to inspect signed bids, leases and deliveries.</p>
        )}
        {messages.map(({ e, message }) => (
          <details key={e.id}>
            <summary>
              <time>{new Date(e.timestamp).toLocaleTimeString()}</time>
              <b>
                {message![0]} → {message![1]}
              </b>
              <span>{message![2]}</span>
              <code>#{e.id}</code>
            </summary>
            <Details value={e.data} />
          </details>
        ))}
      </div>
    </section>
  );
}
