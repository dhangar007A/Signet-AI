import { useState } from "react";
import { ShieldCheck, ChevronRight } from "lucide-react";
import { api, Entry } from "../api";
import { saveJSON } from "./Benchmarks";
export function Details({ value }: { value: unknown }) {
  return <pre>{JSON.stringify(value, null, 2)}</pre>;
}
export function Log({ events }: { events: Entry[] }) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  return (
    <div className="log">
      {events.map((e) => (
        <details
          key={e.id}
          onToggle={(event) => {
            const open = event.currentTarget.open;
            setExpanded((prev) => {
              const next = new Set(prev);
              if (open) next.add(e.id);
              else next.delete(e.id);
              return next;
            });
          }}
        >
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
          {expanded.has(e.id) && <Details value={e} />}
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
        <div className="flex gap-3 flex-wrap">
          <button
            className="secondary"
            onClick={() =>
              api("audit/checkpoint")
                .then((c) => saveJSON("signet-checkpoint.json", c))
                .catch((e) => set({ error: e.message }))
            }
          >
            Save signed checkpoint
          </button>
          <label className="secondary cursor-pointer">
            Compare saved checkpoint
            <input
              className="sr-only"
              type="file"
              accept=".json"
              onChange={async (e) => {
                const file = e.target.files?.[0];
                e.target.value = "";
                if (!file) return;
                try {
                  set(
                    await api(
                      "audit/checkpoint",
                      true,
                      JSON.parse(await file.text()),
                    ),
                  );
                } catch (err) {
                  set({ error: String(err) });
                }
              }}
            />
          </label>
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
        </div>
      </header>
      {result && <Details value={result} />}
      <Log events={[...events].reverse()} />
    </section>
  );
}
