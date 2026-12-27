import { useState } from "react";
import { SlidersHorizontal, ShieldAlert, FileKey, Unplug } from "lucide-react";
const parameters = [
  ["puppets", "Sybil accounts", 3, 10],
  ["spam", "Fake reviews", 1, 30],
  ["replays", "Replayed bids", 1, 20],
  ["citations", "Invented citations", 1, 5],
  ["every", "Failure every N jobs", 1, 3],
] as const;
export function useLab() {
  const [options, set] = useState({
    puppets: 5,
    spam: 5,
    replays: 1,
    citations: 1,
    every: 1,
    fault: "crash",
  });
  const controls = (
    <div className="labControls">
      <h3>
        <SlidersHorizontal size={17} />
        Simulation settings
      </h3>
      <div className="ranges">
        {parameters.map(([key, label, min, max]) => (
          <label key={key}>
            {label}
            <b>{options[key]}</b>
            <input
              type="range"
              min={min}
              max={max}
              value={options[key]}
              onChange={(e) =>
                set({ ...options, [key]: Number(e.target.value) })
              }
            />
          </label>
        ))}
        <label>
          Worker fault
          <select
            value={options.fault}
            onChange={(e) => set({ ...options, fault: e.target.value })}
          >
            <option value="crash">Crash</option>
            <option value="timeout">Timeout</option>
          </select>
        </label>
      </div>
    </div>
  );
  return { options, controls };
}
export const bonus = [
  ["scope", "Scope escalation", "Request a write on a read lease", ShieldAlert],
  ["tamper", "Edited packet", "Change a signed answer", FileKey],
  [
    "worker_failure",
    "Worker failure",
    "Run three jobs with injected faults",
    Unplug,
  ],
] as const;

type Metrics = {
  comparison: {
    policy: string;
    metric: string;
    baseline: number;
    defended: number;
    total: number;
    rejection_rate: number;
  };
  elapsed_ms: number;
  recovery_ms?: number[];
  unseeded_trust?: number;
  after?: { trust: number };
};
export function Comparison({ report }: { report: Metrics }) {
  const c = report.comparison;
  return (
    <div className="contrast">
      <h3>{c.metric}</h3>
      <p>Baseline rule · {c.policy}</p>
      {(
        [
          ["Baseline", c.baseline],
          ["Signet", c.defended],
        ] as const
      ).map(([label, n]) => (
        <div className="contrastRow" key={label}>
          <b>{label}</b>
          <div>
            <i style={{ width: (100 * n) / c.total + "%" }} />
          </div>
          <code>
            {n}/{c.total}
          </code>
        </div>
      ))}
      {report.unseeded_trust !== undefined && (
        <p>
          Same reciprocal jobs · uniform seeds{" "}
          {report.unseeded_trust.toFixed(6)} → approved seeds{" "}
          {report.after?.trust.toFixed(6)}
        </p>
      )}
      <p>
        {report.elapsed_ms} ms total{" "}
        {report.recovery_ms &&
          " · recovery " + report.recovery_ms.join(", ") + " ms"}
      </p>
    </div>
  );
}
