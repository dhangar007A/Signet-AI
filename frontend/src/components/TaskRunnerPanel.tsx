import NetworkMap from "./NetworkMap";
import { Log } from "./AuditLogViewer";
import { Entry, Agent } from "../api";
import { BookOpen, Layers, Clock3, Pause } from "lucide-react";

type Candidate = {
  name: string;
  capability: number;
  trust: number;
  reliability: number;
  score: number;
  rejected: string[];
  proposal?: { pid: number; confidence: number; attempts: number };
};
export function Ranking({ decision }: { decision: Entry }) {
  const rows: Candidate[] = decision.data.candidates;
  return (
    <div className="ranking">
      <p>Skill &amp; permission 45% · EigenTrust 40% · Completion 15%</p>
      {[...rows]
        .sort((a, b) => b.score - a.score)
        .map((c) => (
          <div
            key={c.name}
            className={c.name === decision.data.chosen ? "picked" : ""}
          >
            <div>
              <b>{c.name}</b>
              {c.proposal && (
                <code>
                  Signed · PID {c.proposal.pid} ·{" "}
                  {(c.proposal.confidence * 100).toFixed(0)}% reliability over{" "}
                  {c.proposal.attempts} jobs
                </code>
              )}
            </div>
            {c.rejected.length ? (
              <span>{c.rejected.join(" · ")}</span>
            ) : (
              <>
                <div className="meter" aria-label="Weighted score">
                  <i style={{ width: 45 * c.capability + "%" }} />
                  <i style={{ width: 40 * c.trust + "%" }} />
                  <i style={{ width: 15 * c.reliability + "%" }} />
                </div>
                <strong>{c.score.toFixed(4)}</strong>
              </>
            )}
          </div>
        ))}
    </div>
  );
}

export default function TaskRunnerPanel({
  agents,
  events,
  running,
  topic,
  pause,
}: {
  agents: Agent[];
  events: Entry[];
  running: boolean;
  topic: string;
  pause: (id: string) => void;
}) {
  const start = events.findLastIndex((e) => e.kind === "Task started");
  const trace =
    start < 0
      ? []
      : events
          .slice(start)
          .filter(
            (e) =>
              !["Attack lab", "Signature verified", "Control"].includes(e.kind),
          );
  const decisions = trace.filter((e) => e.kind === "Discovery");
  const complete = trace.some((e) => e.kind === "Task completed");
  const recent = trace.findLast((e) =>
    ["Lease granted", "Artifact", "Failover", "Task stopped"].includes(e.kind),
  );
  const active =
    running && recent?.kind === "Lease granted" ? recent : undefined;
  const ended = trace.findLast((e) => e.kind === "Task stopped");
  return (
    <section className="runner">
      <header>
        <h2>
          <BookOpen />
          Study packet pipeline
        </h2>
        <span
          className={
            "pill " +
            (running ? "running" : complete ? "active" : ended ? "paused" : "")
          }
        >
          {running
            ? "Running"
            : complete
              ? "Verified"
              : ended
                ? "Stopped"
                : "Ready"}
        </span>
      </header>
      <NetworkMap
        agents={agents}
        trace={trace}
        active={active?.data.lease.grantee_id}
      />
      <footer>
        <span>
          <Layers />
          {running ? trace[0]?.data.topic : topic}
        </span>
        <span>5 questions</span>
        <span>
          <Clock3 />
          120s leases
        </span>
      </footer>
      {active && (
        <div className="working-row" aria-live="polite">
          <code>{active.data.lease.allowed_scope[0]}</code>
          <button
            className="secondary kill"
            onClick={() => pause(active.data.lease.grantee_id)}
          >
            <Pause />
            Pause {active.data.worker}
          </button>
        </div>
      )}
      {ended && (
        <p role="alert">
          {ended.data.reason}. Check agent status in the registry before
          retrying.
        </p>
      )}
      {!!decisions.length && (
        <details className="reasoning" open={running}>
          <summary>Why these workers? · {decisions.length} decisions</summary>
          {decisions.map((e) => (
            <details key={e.id} open={e.data.skill === "rubric_synthesis"}>
              <summary>
                {e.data.skill} → {e.data.chosen || "No eligible worker"}
              </summary>
              <Ranking decision={e} />
            </details>
          ))}
        </details>
      )}
      {trace.length > 0 && (
        <details>
          <summary>Execution trace · {trace.length} events</summary>
          <Log events={trace} />
        </details>
      )}
    </section>
  );
}
