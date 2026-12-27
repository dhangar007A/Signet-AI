import { useState } from "react";
import { Download, ShieldCheck, FileWarning, ArrowRight } from "lucide-react";
import { Packet, api } from "../api";

type Check = {
  valid: boolean;
  reason?: string;
  stage?: string;
  signatures: number;
  fingerprint: string;
};
export default function PacketViewer({ packet }: { packet: Packet }) {
  const [index, move] = useState(0),
    [answers, answer] = useState<Record<number, number>>({});
  const [message, show] = useState(""),
    [busy, setBusy] = useState(false);
  const q = packet.quiz.questions[index];
  const score = packet.quiz.questions.filter(
    (item, i) => answers[i] === item.answer,
  ).length;
  async function verify(edit: boolean) {
    setBusy(true);
    try {
      const copy = structuredClone(packet);
      if (edit)
        copy.quiz.questions[0].answer = (copy.quiz.questions[0].answer + 1) % 4;
      const r = await api<Check>("proofs/verify", true, copy);
      show(
        r.valid
          ? r.signatures +
              " signatures verified · " +
              r.fingerprint.slice(0, 16)
          : (edit ? "Changed answer · " : "") +
              r.reason +
              (r.stage ? " · " + r.stage : ""),
      );
    } catch (e) {
      show(String(e));
    } finally {
      setBusy(false);
    }
  }
  function download() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(packet, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "signet-" + packet.task_id + ".json";
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <section className="packet">
      <header>
        <h2>
          <ShieldCheck />
          Verified quiz · {packet.brief.topic}
        </h2>
        <button className="secondary" onClick={download}>
          <Download />
          Save proof
        </button>
      </header>
      <div className="study">
        <article>
          <div className="flex items-center justify-between">
            <code>QUESTION {index + 1} / 5</code>
            <span>{score} correct</span>
          </div>
          <h3>{q.prompt}</h3>
          {q.options.map((o, j) => (
            <button
              key={j}
              disabled={index in answers}
              onClick={() => answer({ ...answers, [index]: j })}
              className={
                "option " +
                (!(index in answers)
                  ? ""
                  : j === q.answer
                    ? "right"
                    : answers[index] === j
                      ? "wrong"
                      : "")
              }
            >
              <b>{"ABCD"[j]}</b>
              {o}
            </button>
          ))}
          {index in answers && <p className="mt-3">{q.explanation}</p>}
          <div className="flex justify-between mt-4">
            <button disabled={index === 0} onClick={() => move(index - 1)}>
              Previous
            </button>
            <button
              onClick={() => {
                if (index === 4) answer({});
                move((index + 1) % 5);
              }}
            >
              {index === 4 ? "Start again" : "Next question"}
              <ArrowRight />
            </button>
          </div>
        </article>
        <aside>
          <h3>Check the evidence</h3>
          <p>
            Three bilateral receipts and a coordinator signature bind the quiz
            to the original sources.
          </p>
          <div className="flex flex-wrap gap-2 my-3">
            <button
              className="secondary"
              disabled={busy}
              onClick={() => verify(false)}
            >
              <ShieldCheck />
              Verify original
            </button>
            <button
              className="secondary"
              disabled={busy}
              onClick={() => verify(true)}
            >
              <FileWarning />
              Change one answer
            </button>
          </div>
          <p role="status">
            {message || "The change is made on a temporary copy."}
          </p>
          <details className="mt-3">
            <summary>View source · {q.source_quote_id}</summary>
            <p>{packet.brief.passages[q.source_quote_id]}</p>
          </details>
          <details>
            <summary>Coordinator DID for offline verification</summary>
            <code>{packet.coordinator}</code>
          </details>
        </aside>
      </div>
    </section>
  );
}
