import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Hexagon,
  Network,
  LayoutGrid,
  Bot,
  FlaskConical,
  ScrollText,
  Play,
} from "lucide-react";
import AgentTable from "./components/AgentTable";
import TaskRunnerPanel from "./components/TaskRunnerPanel";
import AuditLogViewer from "./components/AuditLogViewer";
import AttackLabPanel from "./components/AttackLabPanel";
import { api, State } from "./api";
import "./style.css";
const tabs = ["Overview", "Agents", "Attack lab", "Audit trail"];
function App() {
  const [tab, setTab] = useState(0),
    [state, set] = useState<State>({ agents: [], events: [], running: false });
  const [err, error] = useState(""),
    [offline, disconnect] = useState(false),
    [busy, working] = useState(false);
  const [result, quiz] = useState<any>(),
    [report, show] = useState<any>();
  const cursor = useRef(0);
  useEffect(() => {
    let live = true,
      timer: number;
    async function poll() {
      try {
        const next = await api<State>("state?after=" + cursor.current);
        if (live) {
          cursor.current = next.events.at(-1)?.id ?? cursor.current;
          set((old) => ({ ...next, events: old.events.concat(next.events) }));
          disconnect(false);
        }
      } catch {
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
  }, []);
  async function run(path: string) {
    const job = !path.startsWith("agents/");
    if (job) working(true);
    error("");
    if (path === "tasks") quiz(undefined);
    try {
      const response = await api(path, true);
      if (path === "tasks") quiz(response);
      if (path.startsWith("attacks")) show(response);
    } catch (e) {
      error(String(e));
    } finally {
      if (job) working(false);
    }
  }
  const locked = busy || state.running || offline;
  return (
    <>
      <nav>
        <div className="wrap">
          <strong>
            <span>
              <Hexagon />
              <Network />
            </span>
            AgentMesh
          </strong>
          <div className="tabs">
            {tabs.map((t, i) => {
              const Icon = [LayoutGrid, Bot, FlaskConical, ScrollText][i];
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
                ][tab]
              }
            </h1>
            <p>
              {
                [
                  "Monitor agent collaboration, trust and security.",
                  "Select an agent to inspect its signed card and score history.",
                  "Each simulation runs in a fresh, isolated network.",
                  "Inspect signed actions and verify the SHA-256 chain.",
                ][tab]
              }
            </p>
          </div>
          {!tab && (
            <button
              className="primary"
              disabled={locked}
              onClick={() => run("tasks")}
            >
              <Play fill="currentColor" />
              {state.running ? "Running task…" : "Run 3-agent task"}
            </button>
          )}
        </div>
        {err && <p role="alert">{err}</p>}
        {(tab === 0 || tab === 2) && (
          <div className={!tab ? "panels" : ""}>
            {!tab && (
              <TaskRunnerPanel
                events={state.events}
                running={state.running}
                result={result}
              />
            )}
            <AttackLabPanel run={run} busy={locked} report={report} />
          </div>
        )}
        {tab < 2 && <AgentTable agents={state.agents} change={run} />}
        {tab === 3 && <AuditLogViewer events={state.events} />}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
