import { useState } from "react";
import { Agent, Entry } from "../api";
import {
  Network,
  ScanSearch,
  Layers,
  ShieldCheck,
  ClipboardList,
} from "lucide-react";
import "./network.css";

const positions = [
  [335, 104],
  [105, 46],
  [565, 46],
  [105, 176],
  [565, 176],
];
const icons = [Network, ScanSearch, ClipboardList, ShieldCheck, Layers];

export default function NetworkMap({
  agents,
  trace,
  active,
}: {
  agents: Agent[];
  trace: Entry[];
  active?: string;
}) {
  const [open, select] = useState("");
  const [zoom, setZoom] = useState(100);
  const current = agents.find((a) => a.agent_id === open);
  const deliveries = trace
    .filter((e) => e.kind === "Bilateral receipt")
    .map((e) => e.data.receipt);
  const received = (id: string) =>
    deliveries.some((r) => r.worker === id && r.verified);
  const nodes = agents.slice(0, positions.length);
  return (
    <div className="mesh">
      <div className="zoomBtns">
        <button
          aria-label="Zoom out"
          disabled={zoom <= 100}
          onClick={() => setZoom(zoom - 25)}
        >
          −
        </button>
        <button aria-label="Reset zoom" onClick={() => setZoom(100)}>
          {zoom}%
        </button>
        <button
          aria-label="Zoom in"
          disabled={zoom >= 200}
          onClick={() => setZoom(zoom + 25)}
        >
          +
        </button>
      </div>
      <div className="meshCanvas">
        <svg
          style={{ width: zoom + "%" }}
          viewBox="0 0 670 268"
          role="group"
          aria-label="Live agent network"
        >
          {nodes.slice(1).map((agent, i) => {
            const [x, y] = positions[i + 1];
            const startX = x < 335 ? 305 : 365;
            const d =
              "M" +
              startX +
              " 104 C " +
              (x < 335 ? 220 : 450) +
              " 104 " +
              (x < 335 ? 220 : 450) +
              " " +
              y +
              " " +
              x +
              " " +
              y;
            const live = active === agent.agent_id;
            return (
              <path
                key={agent.agent_id}
                d={d}
                fill="none"
                strokeWidth={1 + agent.trust * 9}
                className={
                  live
                    ? "transmit"
                    : received(agent.agent_id)
                      ? "sent"
                      : "standby"
                }
              />
            );
          })}
          {nodes.map((agent, i) => {
            const [x, y] = positions[i],
              Icon = icons[i],
              id = agent.agent_id;
            const toggle = () => select(open === id ? "" : id);
            return (
              <g
                key={id}
                className={
                  "vertex " +
                  (agent.status === "active" ? "healthy" : "isolated") +
                  (active === id ? " transmitting" : "")
                }
                transform={"translate(" + x + "," + y + ")"}
                tabIndex={0}
                role="button"
                aria-label={"Inspect " + agent.name}
                aria-pressed={open === id}
                onClick={toggle}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    toggle();
                  }
                }}
              >
                <circle r={i ? 29 : 36} className="halo" />
                <circle
                  r={i ? 23 : 30}
                  className={"disc " + (i ? "" : "hub")}
                />
                <Icon
                  x={-12}
                  y={-12}
                  size={24}
                  color={i ? "#4338ca" : "white"}
                />
                <circle
                  cx={i ? 18 : 22}
                  cy={i ? -17 : -21}
                  r="6"
                  stroke="white"
                  strokeWidth={2}
                  className="health"
                />
                <text y={i ? 47 : 54}>{agent.name}</text>
                <text y={i ? 65 : 72} className="number">
                  {agent.trust.toFixed(4)} ·{" "}
                  {active === id
                    ? "leased"
                    : agent.status !== "active"
                      ? agent.status
                      : received(id)
                        ? "delivered"
                        : "active"}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
      <div className="key">
        <span>Available route</span>
        <span>Lease active</span>
        <span>Delivered</span>
        <span>Width = trust</span>
      </div>
      {current && (
        <div className="identity">
          <b>
            {current.name} · {current.owner_id}
          </b>
          <code>{current.agent_id}</code>
          <p>
            {current.description} · {current.status}
          </p>
          <p>
            Recent trust ·{" "}
            {current.history
              .slice(-5)
              .map((n) => n.toFixed(4))
              .join(" → ")}
          </p>
        </div>
      )}
    </div>
  );
}

export function Ring({ events }: { events: Entry[] }) {
  const nodes = events.filter((e) => e.kind === "Registered");
  const center = nodes.find((e) => e.data.name === "ShadyAgent");
  const peers = nodes.filter((e) => e.data.name.startsWith("Sybil_"));
  if (!center) return null;
  const receipts = events
    .filter((e) => e.kind === "Bilateral receipt")
    .map((e) => e.data.receipt);
  return (
    <figure className="ring">
      <svg
        viewBox="0 0 330 248"
        aria-label="Sybil cluster and disconnected seed anchors"
      >
        {nodes
          .filter((n) => n.data.anchor)
          .map((n, i) => (
            <circle key={n.id} cx={22} cy={62 + i * 31} r={8} fill="#14a083" />
          ))}
        <text x="5" y="35">
          Seeds
        </text>
        <path d="M62 28V224" stroke="#adb7c7" strokeDasharray="5 5" />
        {peers.map((n, i) => {
          const a = (i * 2 * Math.PI) / peers.length,
            x = 196 + 96 * Math.cos(a),
            y = 124 + 96 * Math.sin(a);
          const count = receipts.filter((r) =>
            [r.worker, r.requester].includes(n.data.did),
          ).length;
          return (
            <g key={n.id}>
              {count > 0 && (
                <line
                  x1="196"
                  y1="124"
                  x2={x}
                  y2={y}
                  stroke="#ef98a6"
                  strokeWidth={count}
                />
              )}
              <circle cx={x} cy={y} r="13" fill="#ffe2e8" />
              <text x={x} y={y + 4} textAnchor="middle">
                {i + 1}
              </text>
            </g>
          );
        })}
        <rect x="151" y="110" width="90" height="28" rx="8" fill="#ffeced" />
        <text x="196" y="128" textAnchor="middle">
          ShadyAgent
        </text>
      </svg>
      <figcaption>
        {receipts.length} reciprocal jobs · no incoming seed path
      </figcaption>
    </figure>
  );
}
