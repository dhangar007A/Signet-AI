import {
  Fingerprint,
  Users,
  FileWarning,
  ChevronRight,
  FlaskConical,
} from "lucide-react";
import { Log, Details } from "./AuditLogViewer";
import { Ranking } from "./TaskRunnerPanel";
import { Entry } from "../api";
import { Ring } from "./NetworkMap";
import Challenge from "./Challenge";
import TrustTimeline from "./TrustTimeline";
import { useLab, bonus, Comparison } from "./LabControls";
const attacks = [
  ["impersonation", "Impersonation", "Forged signatures & replay"],
  ["fake_reviews", "Fake reviews", "Sybil ring & self-dealing"],
  ["bad_work", "Bad work", "Sabotage & automatic failover"],
];
export default function AttackLabPanel({
  run,
  busy,
  report,
  expanded,
}: {
  run: (path: string, options?: unknown) => void;
  expanded: boolean;
  busy: boolean;
  report: any;
}) {
  const { controls, options } = useLab();
  return (
    <section className={expanded ? "lab fullLab" : "lab"}>
      <header>
        <h2>
          <FlaskConical />
          Attack lab
        </h2>
        <span className="sandbox">{busy ? "Working…" : "Sandbox"}</span>
      </header>
      {expanded && controls}
      {expanded && <Challenge />}
      <div className="cards">
        {attacks.map(([id, title, caption], i) => {
          const Icon = [Fingerprint, Users, FileWarning][i];
          return (
            <button
              key={id}
              disabled={busy}
              onClick={() =>
                run("attacks/" + id, expanded ? options : undefined)
              }
            >
              <span className={"attackIcon a" + i}>
                <Icon />
              </span>
              <div>
                <b>{title}</b>
                <p>{caption}</p>
              </div>
              <ChevronRight size={17} />
            </button>
          );
        })}
        {expanded &&
          bonus.map(([id, title, caption, Icon]) => (
            <button
              key={id}
              disabled={busy}
              onClick={() => run("attacks/" + id, options)}
            >
              <span className="attackIcon c1">
                <Icon />
              </span>
              <div>
                <b>{title}</b>
                <p>{caption}</p>
              </div>
              <ChevronRight size={17} />
            </button>
          ))}
      </div>
      {report && (
        <div className="report">
          <h3>
            {report.before?.name || report.name.replaceAll("_", " ")}
            <span className="pill quarantined">
              {report.after?.status || "Contained"}
            </span>
          </h3>
          <p>{report.attempt}</p>
          {report.name === "fake_reviews" && <Ring events={report.trace} />}
          <p>
            {report.response} {report.proof}
          </p>
          {Array.from(new Set<string>(report.codes)).map((code) => (
            <code key={code}>{code}</code>
          ))}
          <Comparison report={report} />
          {report.before && (
            <div className="comparison">
              {["before", "after"].map((k) => (
                <div key={k}>
                  {k}
                  <b>{report[k].trust.toFixed(6)}</b>
                  {report[k].status}
                </div>
              ))}
            </div>
          )}
          {report.victim_after && (
            <p>ScoutAgent stayed at {report.victim_after.trust.toFixed(6)}.</p>
          )}
          {report.legitimate && (
            <p>Legitimate ScoutAgent · {report.legitimate.trust.toFixed(6)}</p>
          )}
          {report.slash && (
            <p>
              At rejection · {report.slash.before.toFixed(6)} →{" "}
              {report.slash.after.toFixed(6)}
            </p>
          )}
          {report.choices && (
            <>
              <p>{report.choices.join(" → ")}</p>
              <p className="pill active">
                Backup passed · {report.result.quiz.questions.length} verified
                questions
              </p>
              {report.trace
                .filter(
                  (e: Entry) =>
                    e.kind === "Discovery" &&
                    e.data.skill === "rubric_synthesis",
                )
                .map((e: Entry) => (
                  <details key={e.id}>
                    <summary>Why {e.data.chosen}?</summary>
                    <Ranking decision={e} />
                  </details>
                ))}
            </>
          )}
          {Array.from(
            new Set<string>(
              report.trace
                .filter((e: Entry) => e.kind === "Alert")
                .map((e: Entry) => e.data.reason),
            ),
          ).map((reason) => (
            <p key={reason}>Alert · {reason}</p>
          ))}
          {report.slash && (
            <TrustTimeline events={report.trace} name={report.before.name} />
          )}
          <details>
            <summary>Inspect simulation</summary>
            <Log events={report.trace} />
            <Details value={report} />
          </details>
        </div>
      )}
    </section>
  );
}
