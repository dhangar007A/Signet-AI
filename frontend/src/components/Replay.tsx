import { useEffect, useState } from "react";
import { History, ChevronLeft, ChevronRight, Pause, Play } from "lucide-react";
import { Entry } from "../api";
import { Details } from "./AuditLogViewer";

type Member = { name: string; did: string; status: string; trust: number };
type Token = {
  lease_id: string;
  grantee_id: string;
  grantor_id: string;
  expires_at: number;
  allowed_scope: string[];
};

// Fold only the selected prefix. Never read current registry state during replay.
function snapshot(log: Entry[], position: number) {
  const agents = new Map<string, Member>(),
    leases = new Map<string, Token>();
  for (const event of log.slice(0, position + 1)) {
    const d = event.data;
    switch (event.kind) {
      case "Registered":
        agents.set(d.name, {
          name: d.name,
          did: d.did,
          status: "active",
          trust: 0,
        });
        break;
      case "Trust recalculated":
        for (const a of agents.values())
          if (d.changes[a.name]) a.trust = d.changes[a.name].after;
        break;
      case "Lease granted":
        leases.set(d.lease.lease_id, d.lease);
        break;
      case "Artifact":
        leases.delete(d.submission.payload.lease_id);
        break;
      case "Control":
      case "Failover": {
        const a = agents.get(d.agent || d.worker);
        if (a && d.status) a.status = d.status;
        for (const t of leases.values())
          if ([t.grantee_id, t.grantor_id].includes(a?.did ?? ""))
            leases.delete(t.lease_id);
        break;
      }
      case "Task stopped":
      case "Recovered abandoned leases":
        leases.clear();
        break;
    }
  }
  const active = [...leases.values()].filter(
    (t) => t.expires_at * 1000 > log[position].timestamp,
  );
  return { members: [...agents.values()], active };
}

export default function Replay({ events }: { events: Entry[] }) {
  const [source, select] = useState(0),
    [index, seek] = useState<number | null>(null),
    [playing, play] = useState(false);
  const recordings = events
    .filter(
      (e) =>
        e.kind === "Attack lab" ||
        e.kind === "Assessment run" ||
        e.kind === "Training simulation",
    )
    .filter((e) => e.data.trace?.length);
  const log: Entry[] =
    recordings.find((e) => e.id === source)?.data.trace || events;
  const end = log.length - 1;
  const i = Math.min(index ?? end, end);
  useEffect(() => {
    if (!playing) return;
    if (i >= end) {
      play(false);
      return;
    }
    const timer = window.setTimeout(() => seek(i + 1), 500);
    return () => window.clearTimeout(timer);
  }, [playing, i, end]);
  if (!log.length) return null;
  const { members, active } = snapshot(log, i);
  const e = log[i];
  function jump(n: number) {
    play(false);
    seek(n);
  }
  const failure = log.findIndex((x) => x.kind === "Failover");
  const grant = log.findIndex((x) => x.kind === "Lease granted");
  return (
    <section className="toolSection replay">
      <header>
        <h2>
          <History />
          Event replay
        </h2>
        <select
          aria-label="Replay source"
          value={source}
          onChange={(ev) => {
            select(+ev.target.value);
            jump(0);
          }}
        >
          <option value={0}>Main registry</option>
          {recordings
            .slice()
            .reverse()
            .map((r) => (
              <option key={r.id} value={r.id}>
                #{r.id} · {r.data.name || r.kind}
              </option>
            ))}
        </select>
      </header>
      <div className="px-5 pb-4">
        <div className="flex flex-wrap gap-2 items-center">
          <button
            className="secondary"
            aria-label="Previous event"
            disabled={i === 0}
            onClick={() => jump(i - 1)}
          >
            <ChevronLeft />
          </button>
          <button
            className="primary"
            onClick={() => {
              if (i === end) seek(0);
              play(!playing);
            }}
          >
            {playing ? (
              <>
                <Pause />
                Pause replay
              </>
            ) : (
              <>
                <Play />
                Play events
              </>
            )}
          </button>
          <button
            className="secondary"
            aria-label="Next event"
            disabled={i === end}
            onClick={() => jump(i + 1)}
          >
            <ChevronRight />
          </button>
          {grant >= 0 && (
            <button className="secondary" onClick={() => jump(grant)}>
              First lease
            </button>
          )}
          {failure >= 0 && (
            <button className="secondary" onClick={() => jump(failure)}>
              Jump to failover
            </button>
          )}
          <button className="secondary" onClick={() => jump(end)}>
            Last event
          </button>
        </div>
        <input
          type="range"
          min={0}
          max={end}
          value={i}
          aria-label="Event position"
          onChange={(ev) => jump(+ev.target.value)}
        />
        <p role="status">
          #{e.id} / {log.length} · +
          {((e.timestamp - log[0].timestamp) / 1000).toFixed(3)}s ·{" "}
          <b>{e.kind}</b> · {active.length} active leases
        </p>
        <div className="metrics">
          {members.map((a) => (
            <div key={a.did} title={a.did}>
              <p>{a.name}</p>
              <b>{a.trust.toFixed(5)}</b>
              <span className={"pill " + a.status}>{a.status}</span>
              {active
                .filter((t) => t.grantee_id === a.did)
                .map((t) => (
                  <code key={t.lease_id}>{t.allowed_scope.join(", ")}</code>
                ))}
            </div>
          ))}
        </div>
        <details>
          <summary>Recorded event and active grants</summary>
          <Details value={{ event: e, active }} />
        </details>
        <p>
          Read-only · playback advances two events per second. Times reflect the
          original run.
        </p>
      </div>
    </section>
  );
}
