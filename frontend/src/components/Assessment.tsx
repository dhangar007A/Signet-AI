import { useState } from "react";
import { ClipboardCheck, Download, Play } from "lucide-react";
import { api, Entry } from "../api";
import { saveJSON } from "./Benchmarks";
import { Log } from "./AuditLogViewer";

type AssessmentRun = {
  packet: {
    task_id: string;
    grade: { marks: number[]; earned: number; possible: number };
    brief: { answers: (number | null)[]; weights: number[] };
  };
  issuer: string;
  proof: { valid: boolean; signatures: number };
  trace: Entry[];
};
const prompts = ["6 × 7", "45 ÷ 3", "26 − 17", "2⁶"];
export default function Assessment({
  busy,
  lock,
}: {
  busy: boolean;
  lock: (b: boolean) => void;
}) {
  const [answers, set] = useState(["42", "16", "", "64"]),
    [weights, weight] = useState(["2", "3", "1", "4"]);
  const [fault, inject] = useState(true),
    [r, done] = useState<AssessmentRun>(),
    [error, fail] = useState(""),
    [running, start] = useState(false);
  async function grade() {
    lock(true);
    start(true);
    fail("");
    done(undefined);
    try {
      done(
        await api<AssessmentRun>("assessment?simulate_error=" + fault, true, {
          answers: answers.map((a) => (a === "" ? null : Number(a))),
          weights: weights.map(Number),
        }),
      );
    } catch (e) {
      fail(String(e));
    } finally {
      lock(false);
      start(false);
    }
  }
  const failure = r?.trace.find((e) => e.kind === "Failover");
  return (
    <section className="toolSection">
      <header>
        <h2>
          <ClipboardCheck />
          Arithmetic practice
        </h2>
        <span className="sandbox">Synthetic submissions only</span>
      </header>
      <form
        className="px-5 pb-4"
        onSubmit={(e) => {
          e.preventDefault();
          grade();
        }}
      >
        <p>
          Set a response and point value for each item. Leave an answer blank to
          simulate an omission.
        </p>
        <div className="overflow-x-auto my-4">
          <table>
            <thead>
              <tr>
                <th>Exercise</th>
                <th>Answer</th>
                <th>Points</th>
                <th>Verified marks</th>
              </tr>
            </thead>
            <tbody>
              {prompts.map((label, i) => (
                <tr key={label}>
                  <td>{label}</td>
                  <td>
                    <input
                      aria-label={"Answer " + (i + 1)}
                      disabled={busy}
                      type="number"
                      min={-9999}
                      max={9999}
                      value={answers[i]}
                      placeholder="Blank"
                      onChange={(e) => {
                        done(undefined);
                        set(
                          answers.map((a, k) => (k === i ? e.target.value : a)),
                        );
                      }}
                    />
                  </td>
                  <td>
                    <input
                      aria-label={"Points " + (i + 1)}
                      type="number"
                      disabled={busy}
                      required
                      min={1}
                      max={10}
                      value={weights[i]}
                      onChange={(e) => {
                        done(undefined);
                        weight(
                          weights.map((a, k) => (k === i ? e.target.value : a)),
                        );
                      }}
                    />
                  </td>
                  <td>{r ? r.packet.grade.marks[i] : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="flex items-center flex-wrap justify-between gap-3">
          <label>
            <input
              disabled={busy}
              type="checkbox"
              checked={fault}
              onChange={(e) => {
                done(undefined);
                inject(e.target.checked);
              }}
            />{" "}
            Inject one unsupported mark with a matching total
          </label>
          <button disabled={busy} className="primary">
            <Play />
            {running ? "Evaluating…" : "Run assessment"}
          </button>
        </div>
        {error && <p role="alert">{error}</p>}
      </form>
      {r && (
        <article className="px-5 pb-5">
          <h2>
            Verified score · {r.packet.grade.earned} / {r.packet.grade.possible}
          </h2>
          <p>
            {r.trace
              .filter((e) => e.kind === "Discovery")
              .map((e) => e.data.chosen)
              .join(" → ")}
          </p>
          {failure && (
            <p className="negative">
              Rejected · {failure.data.reason.join(", ")} · backup rescored all
              four items.
            </p>
          )}
          <p>
            {r.proof.signatures} signatures verified. Save this temporary
            coordinator DID separately for offline verification.
          </p>
          <code className="break-all">{r.issuer}</code>
          <button
            className="secondary my-3"
            onClick={() =>
              saveJSON("signet-grade-" + r.packet.task_id + ".json", r.packet)
            }
          >
            <Download />
            Save assessment proof
          </button>
          <details>
            <summary>Inspect grading evidence</summary>
            <Log events={r.trace} />
          </details>
        </article>
      )}
    </section>
  );
}
