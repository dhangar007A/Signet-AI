import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutGrid,
  Bot,
  FlaskConical,
  ScrollText,
  Play,
  Presentation,
  ClipboardCheck,
} from "lucide-react";
import AgentTable from "./components/AgentTable";
import Assessment from "./components/Assessment";
import Benchmarks from "./components/Benchmarks";
import Training from "./components/Training";
import TaskRunnerPanel from "./components/TaskRunnerPanel";
import AuditLogViewer from "./components/AuditLogViewer";
import Replay from "./components/Replay";
import AttackLabPanel from "./components/AttackLabPanel";
import { api, State, Brief, Packet, authenticate, AuthRequired } from "./api";
import PacketViewer from "./components/PacketViewer";
import BriefEditor from "./components/BriefEditor";
import JudgeMode from "./components/JudgeMode";
import "./style.css";
import { Console, Health } from "./components/Console";
const tabs = [
  "Overview",
  "Agents",
  "Attack lab",
  "Audit trail",
  "Judge Mode",
  "Assessment",
];
function App() {
  const [tab, setTab] = useState(0),
    [state, set] = useState<State>({ agents: [], events: [], running: false });
  const [err, error] = useState(""),
    [offline, disconnect] = useState(false),
    [busy, working] = useState(false);
  const [brief, setBrief] = useState<Brief>();
  const [result, quiz] = useState<Packet>(),
    [report, show] = useState<any>();
  const cursor = useRef(0);
  const [login, needLogin] = useState(false);
  const [wrong, rejected] = useState(false);
  const completed = state.events.findLast((e) => e.kind === "Task completed")
    ?.data.task;
  useEffect(() => {
    let active = true;
    if (completed && completed !== result?.task_id)
      api<Packet>("tasks/latest")
        .then((packet) => {
          if (active) quiz(packet);
        })
        .catch((e) => error(e.message));
    return () => {
      active = false;
    };
  }, [completed]);
  useEffect(() => {
    let live = true,
      timer: number;
    async function poll() {
      if (login) return;
      try {
        const next = await api<State>("state?after=" + cursor.current);
        if (live) {
          cursor.current = next.events.at(-1)?.id ?? cursor.current;
          set((old) => ({ ...next, events: old.events.concat(next.events) }));
          disconnect(false);
        }
      } catch (e) {
        if (e instanceof AuthRequired) needLogin(true);
        disconnect(true);
      } finally {
        if (live) timer = window.setTimeout(poll, 450);
      }
    }
    poll();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [login]);
  async function run(path: string, options?: unknown) {
    const job = !path.startsWith("agents/");
    if (job) working(true);
    error("");
    try {
      const response = await api<Packet>(
        path,
        true,
        path === "tasks" ? brief : options,
      );
      if (path === "tasks") quiz(response);
      if (path.startsWith("attacks")) show(response);
    } catch (e) {
      error(String(e));
    } finally {
      if (job) working(false);
    }
  }
  const locked = busy || state.running || offline || !state.agents.length;
  if (login)
    return (
      <main className="wrap">
        <section className="signIn">
          <h1>Signet AI</h1>
          <p>Enter the operator token configured on this server.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              authenticate(String(new FormData(e.currentTarget).get("token")));
              rejected(true);
              needLogin(false);
            }}
          >
            <input
              type="password"
              autoComplete="off"
              name="token"
              required
              aria-label="Operator token"
            />
            {wrong && <p role="alert">The token was rejected.</p>}
            <button className="primary">Unlock console</button>
          </form>
        </section>
      </main>
    );
  return (
    <>
      <nav>
        <div className="wrap">
          <strong>
            <img src="/signet.svg" alt="" />
            Signet AI
          </strong>
          <div className="tabs">
            {tabs.map((t, i) => {
              const Icon = [
                LayoutGrid,
                Bot,
                FlaskConical,
                ScrollText,
                Presentation,
                ClipboardCheck,
              ][i];
              return (
                <button
                  className={tab === i ? "selected" : ""}
                  onClick={() => setTab(i)}
                  key={t}
                >
                  <Icon />
                  {t}
                </button>
              );
            })}
          </div>
          <span className="live">{offline ? "Offline" : "Local network"}</span>
        </div>
      </nav>
      <main className="wrap">
        <div className="title">
          <div>
            <h1>
              {
                [
                  "Network overview",
                  "Registered agents",
                  "Attack lab",
                  "Event history",
                  "Judge Mode",
                  "Assessment",
                ][tab]
              }
            </h1>
            <p>
              {
                [
                  "AgentMesh · Discover workers, inspect signed deliveries and challenge the results.",
                  "Select an agent to inspect its signed card and score history.",
                  "Each simulation runs in a fresh, isolated network.",
                  "Inspect signed actions and verify the SHA-256 chain.",
                  "Run the network from registration checks to independent verification.",
                  "Analyze responses, apply a rubric and audit each decision in a separate network.",
                ][tab]
              }
            </p>
          </div>
          {!tab && (
            <div className="flex flex-wrap gap-3">
              <BriefEditor brief={brief} apply={setBrief} disabled={locked} />
              <button
                className="primary"
                disabled={locked}
                onClick={() => run("tasks")}
              >
                <Play fill="currentColor" />
                {state.running ? "Running task…" : "Run 3-agent task"}
              </button>
            </div>
          )}
        </div>
        {err && <p role="alert">{err}</p>}
        {!tab && <Health state={state} />}
        {(tab === 0 || tab === 2) && (
          <div className={!tab ? "panels" : ""}>
            {!tab && (
              <TaskRunnerPanel
                agents={state.agents}
                events={state.events}
                running={state.running}
                topic={brief?.topic || "Distributed systems"}
                pause={(id) => run("agents/" + id + "/pause")}
              />
            )}
            <AttackLabPanel
              run={run}
              busy={locked}
              report={report}
              expanded={tab === 2}
            />
          </div>
        )}
        {!tab && <Console events={state.events} />}
        {!tab && result && !state.running && (
          <PacketViewer key={result.task_id} packet={result} />
        )}
        {tab < 2 && (
          <AgentTable
            agents={state.agents}
            change={run}
            events={state.events}
          />
        )}
        {tab === 1 && <Training />}
        {tab === 2 && <Benchmarks busy={locked} lock={working} />}
        {tab === 5 && <Assessment busy={locked} lock={working} />}
        {tab === 3 && (
          <>
            <Replay events={state.events} />
            <AuditLogViewer events={state.events} />
          </>
        )}
        <div hidden={tab !== 4}>
          <JudgeMode state={state} busy={locked} lock={working} brief={brief} />
        </div>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
