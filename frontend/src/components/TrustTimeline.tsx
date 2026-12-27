import { Entry } from "../api";
type Contribution = {
  source: string;
  local: number;
  weight: number;
  mass: number;
  contribution: number;
};

export default function TrustTimeline({
  events,
  name,
  id,
}: {
  events: Entry[];
  name: string;
  id?: string;
}) {
  const registry = events.filter((e) => e.kind === "Registered");
  const did = id || registry.find((e) => e.data.name === name)?.data.did;
  const labels = Object.fromEntries(
    registry.map((e) => [e.data.did, e.data.name]),
  );
  const revisions = events.filter(
    (e) =>
      e.kind === "Trust recalculated" &&
      e.data.changes[name] &&
      e.data.calculation,
  );
  return (
    <div className="timeline">
      <h3>Trust history · {name}</h3>
      <p>
        Each score combines seed credit and incoming trust. Expand a change to
        inspect the calculation.
      </p>
      {revisions
        .slice(-12)
        .reverse()
        .map((e) => {
          const { changes, calculation, edges } = e.data;
          const change = changes[name],
            math = calculation.agents[did];
          const last = events.findLast(
            (r) => r.id < e.id && r.kind === "Bilateral receipt",
          )?.data.receipt;
          return (
            <details key={e.id}>
              <summary>
                <b>#{e.id}</b> {change.before.toFixed(6)} →{" "}
                {change.after.toFixed(6)}
                <strong className={change.delta < 0 ? "negative" : "positive"}>
                  {change.delta > 0 ? "+" : ""}
                  {change.delta.toFixed(6)}
                </strong>
              </summary>
              <div className="explain">
                {last && (
                  <p>
                    Last receipt · {labels[last.worker]} ·{" "}
                    {last.verified ? "passed" : "failed"}
                  </p>
                )}
                {edges
                  .filter((edge: { target: string }) => edge.target === name)
                  .map(
                    (edge: {
                      source: string;
                      net: number;
                      clipped: number;
                    }) => (
                      <p key={edge.source}>
                        {edge.source} · wins − 3 × failures = {edge.net} ·
                        clipped to {edge.clipped}
                      </p>
                    ),
                  )}
                <code>Seed contribution · {math.seed.toFixed(6)}</code>
                {math.incoming.map((row: Contribution) => (
                  <code key={row.source}>
                    {labels[row.source]} {row.local === 0 ? "(fallback)" : ""} ·
                    0.8 × {row.mass.toFixed(4)} × {row.weight.toFixed(4)} ={" "}
                    {row.contribution.toFixed(6)}
                  </code>
                ))}
                <p>
                  {calculation.iterations} iterations · L1 residual{" "}
                  {calculation.residual.toExponential(2)}
                </p>
              </div>
            </details>
          );
        })}
    </div>
  );
}
