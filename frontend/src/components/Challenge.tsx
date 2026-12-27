import { useState } from "react";
import { api } from "../api";

const cases = {
  signed_wrong: "Signed wrong answer",
  valid: "Valid submission",
  wrong_source: "Real citation, wrong fact",
  misleading: "Unsupported explanation",
  edited: "Reordered choices after signing",
  wrong_answer: "Changed answer after signing",
};
type Result = {
  correct: boolean;
  authentic: boolean;
  accepted: boolean;
  errors: string[];
  submitted: {
    prompt: string;
    answer: number;
    options: string[];
    explanation: string;
  };
  source: string;
};
export default function Challenge() {
  const [kind, choose] = useState("signed_wrong"),
    [question, pick] = useState(1),
    [result, set] = useState<Result>(),
    [error, fail] = useState(""),
    [busy, lock] = useState(false);
  async function test() {
    lock(true);
    fail("");
    set(undefined);
    try {
      set(await api<Result>("challenge", true, { case: kind, question }));
    } catch (e) {
      fail(String(e));
    } finally {
      lock(false);
    }
  }
  return (
    <div className="labControls">
      <h3>Can a valid signature carry a wrong answer?</h3>
      <div className="ranges">
        <label>
          Submission
          <select
            disabled={busy}
            value={kind}
            onChange={(e) => {
              choose(e.target.value);
              set(undefined);
            }}
          >
            {Object.entries(cases).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Question
          <select
            disabled={busy}
            value={question}
            onChange={(e) => {
              pick(+e.target.value);
              set(undefined);
            }}
          >
            {[1, 2, 3, 4, 5].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <button
          className="primary justify-center"
          disabled={busy}
          onClick={test}
        >
          Check submission
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div className="mt-4" role="status">
          <div className="flex flex-wrap gap-3">
            <b className={result.authentic ? "positive" : "negative"}>
              Signature {result.authentic ? "valid" : "invalid"}
            </b>
            <b className={result.correct ? "positive" : "negative"}>
              Content {result.correct ? "correct" : "incorrect"}
            </b>
            <code>
              {result.accepted ? "ACCEPTED" : "REJECTED"} ·{" "}
              {result.errors.join(", ")}
            </code>
          </div>
          <p>
            {result.submitted.prompt}{" "}
            <b>{result.submitted.options[result.submitted.answer]}</b>
          </p>
          <p>{result.submitted.explanation}</p>
          <p>Original source · {result.source}</p>
        </div>
      )}
    </div>
  );
}
