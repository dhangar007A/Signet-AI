import argparse
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rich.console import Console
from rich.table import Table
from backend.attacks.scenarios import SCENARIOS, EXTRAS, LabOptions, run
from backend.core.orchestrator import seed, pipeline
from backend.core.audit import events, verify_chain
from backend.db import Store


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--attack", choices=[*SCENARIOS, *EXTRAS, "all"])
    parser.add_argument(
        "--options", type=LabOptions.model_validate_json, default=LabOptions()
    )
    parser.add_argument(
        "--demo", action="store_true", help="Run teamwork and all three attacks"
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--export", type=Path, help="Write the signed teamwork packet as JSON"
    )
    args = parser.parse_args()
    if args.export and args.attack and not args.demo:
        parser.error("--export requires a teamwork run")
    console = Console(highlight=False, markup=False)
    out = {}
    if args.demo or not args.attack:
        s = Store(":memory:")
        seed(s)
        result = pipeline(s)
        if args.export:
            args.export.write_text(json.dumps(result, indent=2), encoding="utf-8")
            print("Trusted coordinator:", result["coordinator"], file=sys.stderr)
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
    for name in SCENARIOS | EXTRAS:
        if args.attack == name or (
            name in SCENARIOS and (args.demo or args.attack == "all")
        ):
            r = out[name] = run(name, args.options)
            if args.json:
                continue
            table = Table("Identity", "Trust", "Status", title=name)
            for stage in (("before", "after") if "before" in r else ()):
                a = r[stage]
                table.add_row(a["name"] + " " + stage, f'{a["trust"]:.6f}', a["status"])
            if "before" in r:
                console.print(table)
            console.print(r["comparison"], "Elapsed ms", r["elapsed_ms"])
            console.print(r["attempt"], r["codes"], r["response"], r.get("proof", ""))
    if args.json:
        print(json.dumps(out))


if __name__ == "__main__":
    main()
