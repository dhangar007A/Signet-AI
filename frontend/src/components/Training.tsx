import { useState } from "react";
import { GraduationCap } from "lucide-react";
import { api, Entry } from "../api";
import { Log } from "./AuditLogViewer";
type Step = {
  label: string;
  status: string;
  permissions: string[];
  trust: number;
  strikes: number;
  sponsors: number;
};
type TrainingRun = {
  profile: { name: string; owner_id: string; agent_id: string };
  steps: Step[];
  selected: string;
  floor: number;
  trace: Entry[];
};
const stages = [
  ["trial", "First trial"],
  ["promote", "Earn draft access"],
  ["quarantine", "Submit bad work"],
  ["rehabilitate", "Approve retraining"],
];
export default function Training() {
  const [name, setName] = useState("Apprentice");
  const [owner, setOwner] = useState("training");
  const [r, set] = useState<TrainingRun>(),
    [busy, lock] = useState(false),
    [error, fail] = useState("");
  async function run(stage: string) {
    lock(true);
    fail("");
    try {
      set(await api<TrainingRun>("training/" + stage, true, { name, owner }));
    } catch (e) {
      fail(String(e));
    } finally {
      lock(false);
    }
  }
  return (
    <section className="toolSection">
      <header>
        <h2>
          <GraduationCap />
          Newcomer training
        </h2>
        <span className="sandbox">Sandbox</span>
      </header>
      <div className="px-5 pb-5">
        <p>
          Register a quiz writer in a fresh network. Two independent sponsors
          and enough trust unlock drafting. Try owner “atlas” to see why a
          review from the same owner cannot count.
        </p>
        <p className="mt-2 text-sm">
          Use 2–24 letters, digits, hyphens or underscores, starting with a
          letter. Use lowercase for the owner.
        </p>
        <div className="trainee">
          <label>
            Agent name
            <input
              maxLength={24}
              disabled={busy}
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                set(undefined);
              }}
            />
          </label>
          <label>
            Owner ID
            <input
              maxLength={24}
              disabled={busy}
              value={owner}
              onChange={(e) => {
                setOwner(e.target.value);
                set(undefined);
              }}
            />
          </label>
        </div>
        <div className="flex flex-wrap gap-2 my-3">
          {stages.map(([id, title]) => (
            <button
              key={id}
              disabled={busy}
              className="secondary"
              onClick={() => run(id)}
            >
              {title}
            </button>
          ))}
        </div>
        {error && <p role="alert">{error}</p>}
        {r && (
          <>
            <p role="status">
              Registered {r.profile.name} · Owner {r.profile.owner_id} · Builder
              selected · <b>{r.selected}</b> · Trust floor {r.floor.toFixed(3)}
            </p>
            <div className="overflow-x-auto">
              <table>
                <thead>
                  <tr>
                    {[
                      "Milestone",
                      "Trust",
                      "Sponsors",
                      "Strikes",
                      "Status",
                      "Permissions",
                    ].map((k) => (
                      <th key={k}>{k}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {r.steps.map((s, i) => (
                    <tr key={i}>
                      <td>{s.label}</td>
                      <td>{s.trust.toFixed(5)}</td>
                      <td>{s.sponsors}</td>
                      <td>{s.strikes}</td>
                      <td>
                        <span className={"pill " + s.status}>{s.status}</span>
                      </td>
                      <td>
                        <code>{s.permissions.join(" · ")}</code>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <details>
              <summary>Inspect training evidence</summary>
              <Log events={r.trace} />
            </details>
          </>
        )}
      </div>
    </section>
  );
}
