import {
  Fingerprint,
  Users,
  FileWarning,
  ChevronRight,
  FlaskConical,
} from "lucide-react";
import { Log, Details } from "./AuditLogViewer";
const attacks = [
  ["impersonation", "Impersonation", "Forged signatures & replay"],
  ["fake_reviews", "Fake reviews", "Sybil ring & self-dealing"],
  ["bad_work", "Bad work", "Sabotage & automatic failover"],
];
export default function AttackLabPanel({
  run,
  busy,
  report,
}: {
  run: (path: string) => void;
  busy: boolean;
  report: any;
}) {
  return (
    <section className="lab">
      <header>
        <h2>
          <FlaskConical />
          Attack lab
        </h2>
        <span className="sandbox">Sandbox</span>
      </header>
      <div className="cards">
        {attacks.map(([id, title, caption], i) => {
          const Icon = [Fingerprint, Users, FileWarning][i];
          return (
            <button
              key={id}
              disabled={busy}
              onClick={() => run("attacks/" + id)}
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
      </div>
      {report && (
        <div className="report">
          <h3>{report.before.name}</h3>
          <p>{report.attempt}</p>
          <p>
            {report.response} {report.proof}
          </p>
          {Array.from(new Set<string>(report.codes)).map((code) => (
            <code key={code}>{code}</code>
          ))}
          {["before", "after"].map((k) => (
            <p key={k}>
              {k} · {report[k].trust.toFixed(6)} · {report[k].status}
            </p>
          ))}
          {report.slash && (
            <p>
              At rejection · {report.slash.before.toFixed(6)} →{" "}
              {report.slash.after.toFixed(6)}
            </p>
          )}
          {report.choices && <p>{report.choices.join(" → ")}</p>}
          {report.trace
            .filter((e: any) => e.kind === "Alert")
            .map((e: any) => (
              <p key={e.id}>Alert · {e.data.reason}</p>
            ))}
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
