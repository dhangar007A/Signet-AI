import { useState } from "react";
import { ChartColumn, Download } from "lucide-react";
import { api } from "../api";
type Benchmark = {
  metrics: { label: string; count: number; total: number }[];
  rings: {
    puppets: number;
    target_uniform: number;
    target_approved: number;
    iterations: number;
    ring_mass: number;
  }[];
  elapsed_ms: number;
  training_ms: number;
  failover_ms: number;
};
export function saveJSON(filename: string, data: unknown) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export default function Benchmarks({
  busy,
  lock,
}: {
  busy: boolean;
  lock: (v: boolean) => void;
}) {
  const [result, set] = useState<Benchmark>(),
    [error, fail] = useState(""),
    [pending, wait] = useState(false);
  async function run() {
    wait(true);
    lock(true);
    fail("");
    try {
      set(await api<Benchmark>("benchmarks", true));
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
      lock(false);
    }
  }
  return (
    <section className="toolSection">
      <header>
        <h2>
          <ChartColumn />
          Security benchmarks
        </h2>
        <button className="primary" disabled={busy} onClick={run}>
          {pending ? "Testing local scenarios…" : "Run benchmarks"}
        </button>
      </header>
      <div className="px-5 pb-5">
        <p>
          Four synthetic networks, 30 quiz checks and two workflows, including
          one with sabotage. Results describe this sample only.
        </p>
        {error && <p role="alert">{error}</p>}
        {result && (
          <>
            <div className="metrics">
              {result.metrics.map((m) => (
                <div key={m.label}>
                  <b>
                    {m.count} / {m.total}
                  </b>
                  <p>{m.label}</p>
                </div>
              ))}
            </div>
            <h3 className="font-semibold">
              ShadyAgent trust · uniform vs approved seeds
            </h3>
            {result.rings.map((r) => (
              <div className="benchRow" key={r.puppets}>
                <b>{r.puppets} puppets</b>
                <div>
                  <span>
                    <i style={{ width: r.target_uniform * 100 + "%" }} />
                  </span>
                  <span>
                    <i style={{ width: r.target_approved * 100 + "%" }} />
                  </span>
                </div>
                <code>
                  {r.target_uniform.toFixed(4)} → {r.target_approved.toFixed(4)}
                </code>
                <p>{r.iterations} iterations</p>
              </div>
            ))}
            <p>
              Failover to completion · {result.failover_ms} ms &nbsp; Training
              cycle · {result.training_ms} ms &nbsp; Total · {result.elapsed_ms}{" "}
              ms
            </p>
            <button
              className="secondary mt-3"
              onClick={() => saveJSON("signet-benchmarks.json", result)}
            >
              <Download />
              Save benchmark results
            </button>
          </>
        )}
      </div>
    </section>
  );
}
