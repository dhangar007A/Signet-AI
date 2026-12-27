import { useState } from "react";
import { FilePenLine } from "lucide-react";
import { api, Brief } from "../api";

const graph: Brief = {
  topic: "Graph theory",
  passages: {
    G1: "Vertex | A node in a graph",
    G2: "Edge | A connection between vertices",
    G3: "Loop | An edge that joins a vertex to itself",
    G4: "Triangle | A cycle of length three",
    G5: "Tree | A connected undirected graph with no cycles",
    G6: "Leaf | A vertex of degree one in a tree",
  },
};

export default function BriefEditor({
  brief,
  apply,
  disabled,
}: {
  brief?: Brief;
  apply: (b?: Brief) => void;
  disabled: boolean;
}) {
  const [open, setOpen] = useState(false),
    [topic, title] = useState(""),
    [text, write] = useState(""),
    [err, error] = useState("");
  function load(b: Brief) {
    title(b.topic);
    write(
      Object.entries(b.passages)
        .map(([key, v]) => key + " | " + v)
        .join("\n"),
    );
    error("");
  }
  async function edit() {
    setOpen(true);
    try {
      load(brief || (await api<Brief>("brief")));
    } catch {
      error("Could not load the brief. Try again.");
    }
  }
  function save() {
    const passages: Record<string, string> = Object.create(null);
    const concepts = new Set(),
      definitions = new Set();
    for (const line of text.trim().split("\n")) {
      const [id, term, definition, ...extra] = line
        .split("|")
        .map((s) => s.trim());
      if (
        !id ||
        !term ||
        !definition ||
        extra.length ||
        passages[id] ||
        concepts.has(term.toLowerCase()) ||
        definitions.has(definition.toLowerCase())
      ) {
        error(
          "Use a unique ID, concept and definition on each line. Separate them with |.",
        );
        return;
      }
      passages[id] = term + " | " + definition;
      concepts.add(term.toLowerCase());
      definitions.add(definition.toLowerCase());
    }
    if (!topic.trim() || concepts.size < 5 || concepts.size > 30) {
      error("Enter a topic and 5–30 passages.");
      return;
    }
    apply({ topic: topic.trim(), passages });
    setOpen(false);
  }
  return (
    <>
      <button disabled={disabled} className="secondary" onClick={edit}>
        <FilePenLine />
        Edit brief
      </button>
      {open && (
        <dialog open className="editor" aria-label="Study brief">
          <header>
            <h2>Study brief</h2>
            <button onClick={() => setOpen(false)}>Cancel</button>
          </header>
          <div className="flex gap-4">
            <button
              onClick={() => {
                apply(undefined);
                setOpen(false);
              }}
            >
              Restore default
            </button>
            <button onClick={() => load(graph)}>Load graph theory</button>
          </div>
          <label>
            Topic
            <input
              value={topic}
              maxLength={100}
              onChange={(e) => title(e.target.value)}
            />
          </label>
          <label>
            Local sources · ID | Concept | Definition
            <textarea
              rows={8}
              value={text}
              onChange={(e) => write(e.target.value)}
            />
          </label>
          {err && <p role="alert">{err}</p>}
          <button className="primary" onClick={save}>
            Use this brief
          </button>
        </dialog>
      )}
    </>
  );
}
