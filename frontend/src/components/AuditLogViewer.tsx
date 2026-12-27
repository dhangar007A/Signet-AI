import { useState } from "react";
import { ShieldCheck, ChevronRight } from "lucide-react";
import { api, Entry } from "../api";
export function Details({ value }: { value: unknown }) {
  return <pre>{JSON.stringify(value, null, 2)}</pre>;
}
export function Log({ events }: { events: Entry[] }) {
  return (
    <div className="log">
      {events.map((e) => (
        <details key={e.id}>
          <summary>
            <ChevronRight size={15} />
            <time>{new Date(e.timestamp).toLocaleTimeString()}</time>
            <b>{e.kind}</b>{" "}
            {e.data.chosen ||
              e.data.worker ||
              e.data.reason ||
              e.data.name ||
              e.data.agent?.slice(0, 17)}{" "}
            {e.data.passed === true ? " · Passed" : ""}
          </summary>
          {e.data.candidates?.map((c: any) => (
            <p key={c.name}>
              {c.name} · {c.score.toFixed(4)} —{" "}
              {c.rejected.join(", ") || "eligible"}
            </p>
          ))}
          <Details value={e} />
        </details>
      ))}
    </div>
  );
}
export default function AuditLogViewer({ events }: { events: Entry[] }) {
  const [result, set] = useState<any>();
  return (
    <section>
      <header>
        <h2>Audit trail</h2>
        <button
          className="primary"
          onClick={() =>
            api("audit/verify")
              .then(set)
              .catch((e) => set({ error: e.message }))
          }
        >
          <ShieldCheck /> Verify chain
        </button>
      </header>
      {result && <Details value={result} />}
      <Log events={[...events].reverse()} />
    </section>
  );
}
