"""Generate a portable, offline walkthrough from freshly executed scenarios."""

import json
from html import escape
from pathlib import Path
from run_attacks import SCENARIOS, Store, seed, pipeline, events, verify_chain, run


def evidence(report):
    raw = escape(json.dumps(report, indent=2, ensure_ascii=False))
    return (
        f"<details><summary>Inspect signed evidence</summary><pre>{raw}</pre></details>"
    )


s = Store(":memory:")
seed(s)
result = pipeline(s)
trace = events(s)
assert result["audit"]["passed"] and verify_chain(s)["valid"]
steps = ""
for e in trace:
    if e["kind"] == "Discovery":
        d = e["data"]
        winner = next(c for c in d["candidates"] if c["name"] == d["chosen"])
        steps += f'<li><strong>{d["chosen"]}</strong> · {winner["score"]:.4f} · {d["scope"]} · PID {winner["proposal"]["pid"]}</li>'
quiz = "".join(
    f'<p>{escape(q["prompt"])}<br><b>{escape(q["options"][q["answer"]])}</b> · {q["source_quote_id"]}</p>'
    for q in result["quiz"]["questions"]
)
pages = [f"""<small>01 / 04 &nbsp; TEAMWORK</small><h1>Five questions, verified</h1>
<p>Three workers selected by skill (45%), trust (40%) and reliability (15%). Each received a separate 120-second lease.</p>
<ol>{steps}</ol><b>✓ {trace[-1]["data"]["proof"]["signatures"]} signatures verified · {len(trace)} chained events</b><details open><summary>Study quiz</summary>{quiz}</details>
{evidence(dict(result=result,trace=trace))}"""]
for n, name in enumerate(SCENARIOS, 2):
    r = run(name)
    assert r["integrity"]["valid"] and r["after"]["status"] == "quarantined"
    comparison = r["comparison"]
    notes = r.get("proof", "")
    if "unseeded_trust" in r:
        notes += f' With every identity seeded, ShadyAgent reaches {r["unseeded_trust"]:.6f}.'
    if "choices" in r:
        notes = (
            " → ".join(r["choices"])
            + f'<p>At rejection · {r["slash"]["before"]:.6f} → {r["slash"]["after"]:.6f}. Backup quiz verified.</p>'
        )
    if "victim_after" in r:
        notes = f'ScoutAgent stayed at {r["victim_after"]["trust"]:.6f}.'
    pages.append(f"""<small>0{n} / 04 &nbsp; {name.replace("_"," ").upper()}</small>
    <h1>{r["before"]["name"]}</h1><p>{r["attempt"]}</p><code>{" · ".join(dict.fromkeys(r["codes"]))}</code>
    <h2>{r["before"]["trust"]:.6f} {r["before"]["status"]} → {r["after"]["trust"]:.6f} {r["after"]["status"]}</h2>
    <p>{r["response"]}</p><b>{notes}</b>
    <p>{comparison["metric"]} · baseline {comparison["baseline"]}/{comparison["total"]} · Signet {comparison["defended"]}/{comparison["total"]}</p>
    <p>Baseline rule · {comparison["policy"]}</p>{evidence(r)}""")
html = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Signet AI · AgentMesh | Recorded demo</title>
<style>body{margin:5vh auto;width:min(90%,810px);background:#101c30;color:white;font:18px/1.6 system-ui}
section{background:white;color:#1b2943;border-radius:18px;padding:5%;margin:20px auto;overflow-wrap:anywhere}
h1{line-height:1.15;font-size:clamp(26px,5vw,44px);margin:12px 0}small,b{color:#087763}small{font-weight:bold;letter-spacing:2px}
pre{font:13px monospace;white-space:pre-wrap;max-height:42vh;overflow:auto}code{color:#af3458;font-size:15px}
details{margin-top:20px;border-top:1px solid #dce2ec;padding-top:12px}summary{cursor:pointer;color:#5044cb}
button{font:inherit;border:none;border-radius:8px;padding:8px 16px;background:#6456ff;color:white;cursor:pointer}nav{display:flex;gap:10px;flex-wrap:wrap;align-items:center}strong{margin-right:auto}</style>
<nav><strong>Signet AI · Recorded demo</strong><button onclick="show(-1)">← Back</button><button onclick="show(1)">Next →</button></nav>"""
html += "".join("<section>" + page + "</section>" for page in pages)
html += """<script>let i=0;function show(d){i=(i+d+4)%4;document.querySelectorAll('section').forEach((s,j)=>s.hidden=j!==i);window.scrollTo(0,0)}show(0);document.onkeydown=e=>{if(e.key==='ArrowRight')show(1);if(e.key==='ArrowLeft')show(-1)}</script></html>"""
Path(__file__).resolve().parents[1].joinpath("DEMO.html").write_text(
    html, encoding="utf8"
)
