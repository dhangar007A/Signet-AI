import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rich.console import Console
from rich.table import Table
from backend.attacks.scenarios import SCENARIOS, run
from backend.core.orchestrator import seed, pipeline
from backend.core.audit import events, verify_chain
from backend.db import Store


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attack", choices=[*SCENARIOS, "all"])
    parser.add_argument(
        "--demo", action="store_true", help="Run teamwork and all three attacks"
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    console = Console(highlight=False, markup=False)
    out = {}
    if args.demo or not args.attack:
        s = Store(":memory:")
        seed(s)
        result = pipeline(s)
        trace = events(s)
        out["teamwork"] = dict(**result, trace=trace, integrity=verify_chain(s))
        if not args.json:
            table = Table("Discovery", "Selected", "Score", "Scope")
            for e in trace:
                if e["kind"] == "Discovery":
                    d = e["data"]
                    winner = next(
                        x for x in d["candidates"] if x["name"] == d["chosen"]
                    )
                    table.add_row(
                        d["skill"], d["chosen"], f'{winner["score"]:.4f}', d["scope"]
                    )
            console.print(table)
            for q in result["quiz"]["questions"]:
                console.print(
                    q["prompt"], q["options"][q["answer"]], q["source_quote_id"]
                )
            console.print("Audit", result["audit"], verify_chain(s))
        s.db.close()
    for name in SCENARIOS:
        if args.demo or args.attack in ("all", name):
            r = out[name] = run(name)
            if args.json:
                continue
            table = Table("Identity", "Trust", "Status", title=name)
            for stage in ("before", "after"):
                a = r[stage]
                table.add_row(a["name"] + " " + stage, f'{a["trust"]:.6f}', a["status"])
            console.print(table)
            console.print(r["attempt"], r["codes"], r["response"], r.get("proof", ""))
    if args.json:
        print(json.dumps(out))


if __name__ == "__main__":
    main()
