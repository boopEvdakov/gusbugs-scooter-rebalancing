"""python -m unittest shared_bench/test_solver_v2.py -v"""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "benchmarks_v2")]
import benchmark as B  # noqa: E402
import solver_v2 as S  # noqa: E402


def line_case(events):
    """A -1km- B -1km- C (1 minute per edge), plus a long detour A -5km- C."""
    def e(a, b, km, mins):
        return {"id": f"{a}_{b}", "from": a, "to": b, "distance_km": km,
                "travel_minutes": dict.fromkeys(("morning", "daytime", "evening", "night"), mins)}
    edges = [e("A", "B", 1, 1), e("B", "C", 1, 1), e("A", "C", 5, 5), e("C", "A", 5, 5)]
    return {"period": "daytime", "edges": edges}, events


class NetworkLeg(unittest.TestCase):
    def leg(self, events, t=0.0):
        case, ev = line_case(events)
        return S.Network(case, ev).leg("A", "C", t)

    def test_closure_not_on_the_path_is_ignored(self):
        # the closed road is the detour, which the short path never uses
        km, mins, edges = self.leg([{"at_minute": 1, "edge_ids": ["C_A"]}])
        self.assertEqual(edges, ["A_B", "B_C"])

    def test_van_enters_before_the_closure(self):
        # B_C is entered at minute 1, closed at minute 1.5: still allowed
        km, mins, edges = self.leg([{"at_minute": 1.5, "edge_ids": ["B_C"]}])
        self.assertEqual(edges, ["A_B", "B_C"])

    def test_entry_exactly_at_the_closure_minute_is_refused(self):
        # the evaluator applies a closure before new entries in the same minute
        km, mins, edges = self.leg([{"at_minute": 1, "edge_ids": ["B_C"]}])
        self.assertEqual(edges, ["A_C"])

    def test_second_event_not_on_the_path_does_not_remove_the_first(self):
        # event 1 closes A_B at minute 0.5 (the van is already on it), event 2 is elsewhere
        km, mins, edges = self.leg([{"at_minute": 0.5, "edge_ids": ["A_B"]},
                                    {"at_minute": 3, "edge_ids": ["C_A"]}])
        self.assertEqual(edges, ["A_B", "B_C"])


class RegressionCodexP6(unittest.TestCase):
    def test_hard_daytime_s22_leg(self):
        """Codex found that v0's leg n023 -> n006 at minute 0 avoided a road it could use."""
        case = B.read_json(HERE.parent / "benchmarks_v2" / "cases" / "hard_daytime_s22.json")
        net = S.Network(case, case["events"])
        km, mins, edges = net.leg("n023", "n006", 0.0)
        free = S.Network(case, []).leg("n023", "n006", 0.0)
        entered = {e: t for e, t in zip(edges, _entries(net, edges))}
        for ev in case["events"]:
            for eid in ev["edge_ids"]:
                if eid in entered:
                    self.assertLess(entered[eid], ev["at_minute"])
        self.assertAlmostEqual(km, free[0])          # 2.31 km: the closures do not touch this leg in time


def _entries(net, edges):
    t, out = 0.0, []
    for eid in edges:
        out.append(t)
        t += net.minutes(net.edges[eid])
    return out


class SolvesOfficially(unittest.TestCase):
    def test_control_cases_complete(self):
        for p in sorted((HERE.parent / "benchmarks_v2" / "cases").glob("edge_*.json")):
            case = B.read_json(p)
            for sol in (S.solve_static(case)[0], S.solve_dynamic(case)[0], S.solve_dynamic(case, replan=False)[0]):
                r = B.evaluate(case, sol)
                self.assertTrue(r["complete"], p.name)


if __name__ == "__main__":
    unittest.main()
