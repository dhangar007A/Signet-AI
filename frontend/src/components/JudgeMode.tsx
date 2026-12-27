import { useRef, useState } from "react";
import {
  Play,
  CheckCircle2,
  Download,
  ArrowRight,
  Circle,
  LoaderCircle,
} from "lucide-react";
import { api, State, Packet, Entry } from "../api";
import NetworkMap, { Ring } from "./NetworkMap";
import { Comparison } from "./LabControls";
import { Ranking } from "./TaskRunnerPanel";
import "./judge.css";

const stages = [
  ["Identity", "Check signed registrations"],
  ["Teamwork", "Discover, lease and deliver"],
  ["Selection", "Compare signed proposals"],
  ["Impersonation", "Try a forgery and replay"],
  ["Fake reviews", "Measure the Sybil ring"],
  ["Bad work", "Reject and recover"],
  ["Proof", "Change a signed answer"],
  ["Integrity", "Verify the audit chain"],
];

type Finding = { title: string; note: string; evidence: Record<string, any> };

async function inspect(
  index: number,
  findings: Finding[],
  brief?: unknown,
): Promise<Finding> {
  if (index === 0) {
    const s = await api<State>("state");
    const registrations = s.events.filter((e) => e.kind === "Registered");
    const active = s.agents.filter((a) => a.status === "active");
    if (
      !s.agents.length ||
      !s.agents.every((a) =>
        registrations.some((e) => e.data.did === a.agent_id),
      )
    )
      throw Error("Missing registration evidence");
    return {
      title: s.agents.length + " signed cards verified",
      note:
        active.length +
        " active participants. Select any node to inspect its identity.",
      evidence: {
        agents: s.agents,
        registrations,
        after: s.events.at(-1)?.id || 0,
      },
    };
  }
  if (index === 1) {
    const packet = await api<Packet>("tasks", true, brief);
    const state = await api<State>("state?after=" + findings[0].evidence.after);
    const events = state.events.filter((e) => e.kind !== "Attack lab");
    const chosen = events
      .filter((e) => e.kind === "Discovery")
      .map((e) => e.data.chosen);
    return {
      title: packet.quiz.questions.length + " questions delivered",
      note: chosen.join(" → "),
      evidence: { packet, events },
    };
  }
  if (index === 2) {
    const events: Entry[] = findings[1].evidence.events;
    const bids = events.filter((e) => e.kind === "Signed proposal");
    const decision = events.findLast(
      (e) => e.kind === "Discovery" && e.data.skill === "rubric_synthesis",
    );
    if (!decision || !bids.length) throw Error("No signed bids recorded");
    return {
      title: bids.length + " signed proposals",
      note:
        decision.data.chosen +
        " won synthesis. Ranking uses verified history, skill fit and live trust.",
      evidence: { decision, bids },
    };
  }
  if (index <= 5) {
    const scenario = ["impersonation", "fake_reviews", "bad_work"][index - 3];
    const r = await api<any>("attacks/" + scenario, true);
    if (
      !r.integrity.valid ||
      r.comparison.defended !== 0 ||
      r.after.status !== "quarantined"
    )
      throw Error("Defense check failed for " + scenario);
    return {
      title: r.before.name + " quarantined",
      note: r.response,
      evidence: r,
    };
  }
  if (index === 6) {
    const packet = findings[1].evidence.packet as Packet;
    const original = await api<any>("proofs/verify", true, packet);
    const edited = structuredClone(packet);
    const q = edited.quiz.questions[0];
    q.answer = (q.answer + 1) % 4;
    const changed = await api<any>("proofs/verify", true, edited);
    if (!original.valid || changed.reason !== "ARTIFACT_CHANGED")
      throw Error("Proof check failed");
    return {
      title: original.signatures + " signatures verified",
      note: "The original passed. Changing just one answer invalidated the builder receipt.",
      evidence: { original, changed },
    };
  }
  const chain = await api<any>("audit/verify");
  if (!chain.valid)
    throw Error("Broken audit chain at event " + chain.first_invalid);
  return {
    title: chain.count + " linked events verified",
    note: "The report includes the signed quiz, proposal evidence, lab traces and this audit checkpoint.",
    evidence: chain,
  };
}

function save(rows: Finding[]) {
  const report = {
    format: "signet.judge.v1",
    generated_at: new Date().toISOString(),
    findings: rows,
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "signet-report-" + rows[1].evidence.packet.task_id + ".json";
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function JudgeMode({
  state,
  brief,
  busy,
  lock,
}: {
  state: State;
  brief?: unknown;
  busy: boolean;
  lock: (value: boolean) => void;
}) {
  const [rows, setRows] = useState<Finding[]>([]),
    [index, select] = useState(0),
    [playing, play] = useState(false);
  const [error, fail] = useState(""),
    [fast, skip] = useState(false);
  const stop = useRef(false),
    wake = useRef<() => void>();
  const data = rows[index],
    e = data?.evidence;
  const trace = state.events.slice(
    Math.max(
      0,
      state.events.findLastIndex((e) => e.kind === "Task started"),
    ),
  );
  const last = trace.findLast((e) =>
    ["Artifact", "Failover", "Lease granted", "Task stopped"].includes(e.kind),
  );
  const active =
    state.running && last?.kind === "Lease granted"
      ? last.data.lease.grantee_id
      : undefined;

  async function start() {
    lock(true);
    play(true);
    fail("");
    setRows([]);
    stop.current = false;
    const results: Finding[] = [];
    const started = Date.now();
    try {
      for (let i = 0; i < stages.length && !stop.current; i++) {
        select(i);
        results.push(await inspect(i, results, brief));
        setRows([...results]);
        if (!fast && !stop.current && i < stages.length - 1) {
          const ms = Math.max(
            1800,
            started +
              [7500, 23000, 33000, 44000, 56000, 72000, 83000][i] -
              Date.now(),
          );
          await new Promise<void>((resolve) => {
            const timer = window.setTimeout(resolve, ms);
            wake.current = () => {
              window.clearTimeout(timer);
              resolve();
            };
          });
          wake.current = undefined;
        }
      }
    } catch (err) {
      fail(String(err));
    } finally {
      play(false);
      lock(false);
    }
  }
  return (
    <section className="judge">
      <header>
        <h2>Live walkthrough</h2>
        {document.fullscreenEnabled && (
          <button
            className="secondary"
            onClick={() => {
              if (document.fullscreenElement) document.exitFullscreen();
              else document.querySelector(".judge")?.requestFullscreen();
            }}
          >
            Toggle full screen
          </button>
        )}
        <div className="flex gap-3 items-center flex-wrap">
          {playing ? (
            <>
              <button
                className="secondary"
                onClick={() => {
                  stop.current = true;
                  wake.current?.();
                }}
              >
                Stop after step
              </button>
              <button
                disabled={!data}
                className="primary"
                onClick={() => wake.current?.()}
              >
                Next now
                <ArrowRight />
              </button>
            </>
          ) : (
            <>
              <label>
                <input
                  type="checkbox"
                  checked={fast}
                  onChange={(ev) => skip(ev.target.checked)}
                />{" "}
                Skip pauses
              </label>
              <button className="primary" disabled={busy} onClick={start}>
                <Play />
                Start walkthrough
              </button>
            </>
          )}
          {rows.length === stages.length && (
            <button className="secondary" onClick={() => save(rows)}>
              <Download />
              Save report
            </button>
          )}
        </div>
      </header>
      <div className="theater">
        <aside>
          {stages.map(([name, label], i) => {
            const Icon = rows[i]
              ? CheckCircle2
              : playing && i === index
                ? LoaderCircle
                : Circle;
            return (
              <button
                key={name}
                disabled={playing || !rows[i]}
                onClick={() => select(i)}
                className={i === index ? "focus" : ""}
              >
                <Icon
                  className={
                    rows[i]
                      ? "positive"
                      : playing && index === i
                        ? "animate-spin"
                        : ""
                  }
                />
                <span>
                  {name}
                  <small>{label}</small>
                </span>
              </button>
            );
          })}
        </aside>
        <div className="scene" aria-live="polite">
          <code>
            STEP {index + 1} / 8 · {stages[index][0].toUpperCase()}
          </code>
          <h2>
            {data?.title ||
              (playing
                ? stages[index][1] + "…"
                : "Who can we trust with a quiz?")}
          </h2>
          <p>
            {data?.note ||
              (!playing
                ? "The guided run takes about 90 seconds. It adds one live task and runs three attacks in disposable networks."
                : "Waiting for signed evidence from the local network.")}
          </p>
          {error && <p role="alert">{error}</p>}
          {index < 2 && (
            <NetworkMap
              agents={state.agents}
              trace={index === 1 ? trace : []}
              active={active}
            />
          )}
          {index === 1 && e && (
            <blockquote>
              {e.packet.quiz.questions[0].prompt}
              <p>{e.packet.quiz.questions[0].explanation}</p>
            </blockquote>
          )}
          {index === 2 && e && <Ranking decision={e.decision} />}
          {index === 4 && e && <Ring events={e.trace} />}
          {index >= 3 && index <= 5 && e && (
            <>
              <Comparison report={e as any} />
              <code>{[...new Set(e.codes)].join(" · ")}</code>
              {e.choices && (
                <p>
                  {e.choices.join(" → ")}
                  <br />
                  Trust at rejection · {e.slash.before.toFixed(6)} →{" "}
                  {e.slash.after.toFixed(6)}
                </p>
              )}
            </>
          )}
          {index >= 6 && e && <pre>{JSON.stringify(e, null, 2)}</pre>}
        </div>
      </div>
    </section>
  );
}
