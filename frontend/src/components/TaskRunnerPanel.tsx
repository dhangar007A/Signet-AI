import { Avatar } from "./AgentTable";
import { Log, Details } from "./AuditLogViewer";
import { Entry } from "../api";
import { BookOpen, Layers, Clock3, CheckCircle2 } from "lucide-react";
export default function TaskRunnerPanel({
  events,
  result,
  running,
}: {
  events: Entry[];
  result: any;
  running: boolean;
}) {
  const start = events.findLastIndex((e) => e.kind === "Task started");
  const trace =
    start < 0
      ? []
      : events
          .slice(start)
          .filter(
            (e) => !["Attack lab", "Signature verified"].includes(e.kind),
          );
  const done = trace.filter(
    (e) => e.kind === "Verification" && e.data.passed,
  ).length;
  return (
    <section className="runner">
      <header>
        <h2>
          <BookOpen />
          Study packet pipeline
        </h2>
        <span
          className={
            "pill " + (running ? "running" : done === 3 ? "active" : "")
          }
        >
          {running
            ? "Running"
            : done === 3
              ? "Verified"
              : trace.length
                ? "Stopped"
                : "Ready"}
        </span>
      </header>
      <div className="diagram">
        {["ScoutAgent", "QuizBuilderAgent", "AuditVerifierAgent"].map(
          (name, i) => (
            <div key={name} className={running && done === i ? "working" : ""}>
              <Avatar index={i} />
              <b>{name}</b>
              <p>{["Extract facts", "Build quiz", "Verify answers"][i]}</p>
              {done > i && <CheckCircle2 className="check" size={17} />}
            </div>
          ),
        )}
      </div>
      <footer>
        <span>
          <Layers />
          Distributed systems
        </span>
        <span>5 questions</span>
        <span>
          <Clock3 />
          120s leases
        </span>
      </footer>
      {trace.length > 0 && (
        <details open={running}>
          <summary>Execution trace · {trace.length} events</summary>
          <Log events={trace} />
        </details>
      )}
      {result && (
        <details open>
          <summary>Verified quiz · 5 questions</summary>
          {result.quiz.questions.map((q: any, i: number) => (
            <article key={i}>
              <b>
                {i + 1}. {q.prompt}
              </b>
              <ol>
                {q.options.map((o: string, j: number) => (
                  <li
                    key={j}
                    className={
                      j === q.answer ? "text-emerald-700 font-semibold" : ""
                    }
                  >
                    {j === q.answer ? "✓ " : ""}
                    {o}
                  </li>
                ))}
              </ol>
              <p>
                {q.bloom} · {q.explanation}
              </p>
            </article>
          ))}
          <Details value={result.packet} />
        </details>
      )}
    </section>
  );
}
