import { useState } from "react";
import {
  Pause,
  Play,
  OctagonX,
  ChevronRight,
  ScanSearch,
  ClipboardList,
  ShieldCheck,
  Workflow,
  Layers,
} from "lucide-react";
import { Agent, Entry } from "../api";
import TrustTimeline from "./TrustTimeline";
import { Details } from "./AuditLogViewer";
export const icons = [ScanSearch, ClipboardList, ShieldCheck, Workflow, Layers];
export function Avatar({ index }: { index: number }) {
  const Icon = icons[index];
  return (
    <span className={"avatar c" + index}>
      <Icon />
    </span>
  );
}
export default function AgentTable({
  events,
  agents,
  change,
}: {
  agents: Agent[];
  events: Entry[];
  change: (path: string) => void;
}) {
  const [selected, set] = useState<Agent>();
  const current = agents.find((a) => a.agent_id === selected?.agent_id);
  return (
    <section className="registry">
      <header>
        <h2>
          Agent registry <small>{agents.length}</small>
        </h2>
        <span>{agents.filter((a) => a.status === "active").length} active</span>
      </header>
      <div className="overflow-x-auto">
        <table>
          <thead>
            <tr>
              {[
                "Agent",
                "Owner",
                "Capability",
                "EigenTrust",
                "Status",
                "Controls",
              ].map((k) => (
                <th key={k}>{k}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {agents.map((a, i) => (
              <tr key={a.agent_id}>
                <td>
                  <button className="name" onClick={() => set(a)}>
                    <Avatar index={i === 4 ? 4 : (i + 3) % 4} />
                    <span>
                      {a.name}
                      <code>
                        {a.agent_id.slice(0, 13)}…{a.agent_id.slice(-5)}
                      </code>
                    </span>
                    <ChevronRight size={14} />
                  </button>
                </td>
                <td>{a.owner_id}</td>
                <td>
                  <code className="tag">
                    {a.capabilities[0]?.tag || "coordination"}
                  </code>
                  <code>{a.allowed_permissions.join(", ")}</code>
                </td>
                <td>
                  <div className="flex items-center gap-3 font-mono">
                    {a.trust.toFixed(4)}
                    <svg width="58" height="22" viewBox="0 0 58 22">
                      <polyline
                        points={(a.history.length === 1
                          ? [...a.history, ...a.history]
                          : a.history
                        )
                          .map((v, j, h) =>
                            [(j * 57) / (h.length - 1), 21 - v * 40].join(","),
                          )
                          .join(" ")}
                        stroke="#109c80"
                        strokeWidth="2"
                        fill="none"
                      />
                    </svg>
                  </div>
                </td>
                <td>
                  <span className={"pill " + a.status}>{a.status}</span>
                </td>
                <td>
                  <div className="flex gap-2">
                    {a.status !== "revoked" &&
                      [
                        a.status === "active"
                          ? "pause"
                          : a.status === "quarantined"
                            ? "release"
                            : "resume",
                        "kill",
                      ].map((action) => (
                        <button
                          key={action}
                          className={"control " + action}
                          aria-label={action + " " + a.name}
                          title={action}
                          onClick={() => {
                            if (
                              action !== "kill" ||
                              confirm(
                                "Permanently revoke " +
                                  a.name +
                                  " and cancel its leases?",
                              )
                            )
                              change("agents/" + a.agent_id + "/" + action);
                          }}
                        >
                          {action === "kill" ? (
                            <OctagonX />
                          ) : action === "pause" ? (
                            <Pause />
                          ) : (
                            <Play />
                          )}
                        </button>
                      ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {current && (
        <dialog open className="agent-dialog">
          <header>
            <h2>{current.name}</h2>
            <button onClick={() => set(undefined)}>Close</button>
          </header>
          <p>{current.description}</p>
          <p>{current.allowed_permissions.join(", ")}</p>
          <TrustTimeline
            events={events}
            name={current.name}
            id={current.agent_id}
          />
          <details>
            <summary>Signed card and history</summary>
            <Details value={current} />
          </details>
        </dialog>
      )}
    </section>
  );
}
