"""Files for the shared visualizer (vizualizator.html): case, our solution, our reroute log.

python shared_bench/export_for_visualizer.py medium_daytime_s110 [more case ids] [--planner ga|sa]

For each case: the closures are announced only when they happen, and our solver re-plans (A* paths,
SA or GA order of stops). Writes three files to shared_bench/results/visualizer/:
- <case>.case.json      the case as it is;
- <case>.solution.json  our solution with explicit edge_ids, checked here by the official benchmark.py;
- <case>.reroutes.json  {"reroutes": [...]} in the format of shared/VIZUALIZATOR_GUIDE.md, section 6.1.

In the visualizer load them through "Case JSON", "Solution JSON" and "Reroute log".
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "benchmarks_v2")]
import benchmark as B  # noqa: E402
import solver_v2 as S  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--planner", default="sa", choices=["sa", "ga"])
    args = ap.parse_args()
    out = HERE / "results" / "visualizer"
    out.mkdir(parents=True, exist_ok=True)
    for cid in args.cases:
        case = B.read_json(HERE.parent / "benchmarks_v2" / "cases" / f"{cid}.json")
        sol, info = S.solve_dynamic(case, seed=case.get("seed", 0), planner=args.planner,
                                    time_limit=1.5 if args.planner == "ga" else None)
        r = B.evaluate(case, sol)
        for name, obj in (("case", case), ("solution", sol), ("reroutes", {"reroutes": info["reroutes"]})):
            (out / f"{cid}.{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{cid}: complete {r['complete']}, {r['distance_km']:.2f} km, {r['makespan_minutes']:.1f} min, "
              f"{len(info['reroutes'])} reroutes -> {out}")


if __name__ == "__main__":
    main()
