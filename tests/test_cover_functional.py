"""ROADMAP 33: functional coverage closure: the agents see how a cover point is counted (no RTL)."""
import json
import tempfile
import unittest
from pathlib import Path

from nnc import closure
from nnc.agents.backend import AgentResult

REPO = Path(__file__).resolve().parents[1]
PCPI = REPO / "designs" / "c_pcpi_mul"


class Recorder:
    """A fake backend: records every task, answers with the given outputs in turn."""
    name = "fake"

    def __init__(self, *outputs):
        self.outputs = list(outputs)
        self.tasks = []

    def run(self, task, log_dir):
        self.tasks.append(task)
        return AgentResult(self.outputs.pop(0), "fake", None, 0.0, {})


def results_with_missed(*ids):
    return {"coverage": {"uncovered": [{"metric": "functional", "file": "nnc_cov.sv", "line": 0, "what": i,
                                        "points": 1, "detail": [f"{i} title: condition"]} for i in ids]}}


class CoverExcerptTest(unittest.TestCase):
    def test_counters_and_report_are_left_out(self):
        text = (PCPI / "verif" / "sva" / "nnc_cov.sv").read_text(encoding="utf-8")
        ex = closure.cover_excerpt(text)
        self.assertNotIn("hits_COVP_001 = 0", ex)
        self.assertNotIn("NNC_COVER", ex)
        self.assertNotIn("final begin", ex)
        self.assertIn("wire       done      = pcpi_valid && pcpi_ready;", ex)   # how a completion is counted
        self.assertIn("// COVP-031:", ex)
        self.assertTrue(ex.rstrip().endswith("endmodule"))
        self.assertLess(len(ex), len(text))


class AnalyseTest(unittest.TestCase):
    def test_the_analyst_is_told_how_points_are_counted(self):
        fake = Recorder({"scenarios": [], "unreachable": []})
        with tempfile.TemporaryDirectory() as t:
            files = {"contract.json": Path(t) / "c.json", closure.COVER_FILE: PCPI / "verif" / "sva" / "nnc_cov.sv"}
            closure.analyse(results_with_missed("COVP-001"), "functional", files, fake, Path(t), 2, "opus", [])
        task = fake.tasks[0]
        self.assertIn("rising edge", task.instructions)
        self.assertIn(closure.COVER_FILE, task.instructions)
        self.assertNotIn(closure.COVER_FILE, [k for k in task.inputs if k.startswith("rtl/")])

    def test_no_cover_module_no_sampling_text(self):
        fake = Recorder({"scenarios": [], "unreachable": []})
        with tempfile.TemporaryDirectory() as t:
            closure.analyse(results_with_missed("COVP-001"), "functional", {}, fake, Path(t), 2, "opus", [])
            closure_line = Recorder({"scenarios": [], "unreachable": []})
            closure.analyse({"coverage": {"uncovered": []}}, "line", {closure.COVER_FILE: Path(t)}, closure_line,
                            Path(t), 2, "opus", [])
        self.assertNotIn("HOW THE FUNCTIONAL COVER POINTS", fake.tasks[0].instructions)
        self.assertNotIn("HOW THE FUNCTIONAL COVER POINTS", closure_line.tasks[0].instructions)


class WriteTestsTest(unittest.TestCase):
    def test_the_writer_sees_the_cover_module_and_the_points_it_aims_at(self):
        contract = json.loads((PCPI / "work" / "contract.json").read_text(encoding="utf-8"))
        rules = json.loads((PCPI / "work" / "rules.json").read_text(encoding="utf-8"))
        chk = contract["checks"][0]["id"]
        code = ("import cocotb\nfrom nnc_cocotb import *\n\n@cocotb.test()\nasync def test_cov_201_mul(dut):\n"
                f'    """COV-201: checks {chk}."""\n    assert True\n')
        fake = Recorder({"code": code})
        sc = [{"id": "COV-201", "points": [0], "checks": [chk], "rules": [], "stimulus": "Issue a MUL and hold it.",
               "cover_ids": ["COVP-001"]}]
        with tempfile.TemporaryDirectory() as t:
            got, problems = closure.write_tests(contract, rules, sc, PCPI / "verif" / "tests" / "test_c_pcpi_mul.py",
                                                fake, Path(t), 2, "opus", closure.Usage(), cover_code=(
                                                    PCPI / "verif" / "sva" / "nnc_cov.sv").read_text(encoding="utf-8"))
        self.assertEqual(problems, [])
        prompt = fake.tasks[0].instructions
        self.assertIn("COVER POINTS TO HIT: COVP-001", prompt)
        self.assertIn("COVER MODULE (verif/sva/nnc_cov.sv", prompt)
        self.assertIn("done      = pcpi_valid && pcpi_ready", prompt)
        self.assertIn("rising edge", prompt)


class OpenFindingsTest(unittest.TestCase):
    def test_only_failures_triaged_not_b_are_open_findings(self):
        tri = {"analyses": [{"failure": "CHK-001 'wait held' 4816 fails", "most_likely": "C_spec_unclear"},
                            {"failure": "CHK-0012 other", "most_likely": "A_rtl_bug"},
                            {"failure": "test_x: expected 1 got 0", "most_likely": "B_test_wrong"}]}
        got = closure.open_findings(["CHK-001", "CHK-002", "test_x"], tri)
        self.assertEqual(got, [{"failure": "CHK-001", "verdict": "C_spec_unclear"}])
        self.assertEqual(closure.open_findings(["CHK-001"], {}), [])

    def test_the_committed_c_pcpi_mul_triage(self):
        tri = json.loads((PCPI / "work" / "triage.json").read_text(encoding="utf-8"))
        self.assertEqual(closure.open_findings(["CHK-001"], tri), [{"failure": "CHK-001", "verdict": "C_spec_unclear"}])
        new = closure.open_findings(["test_cov_101_mul_hold_ready", "test_cov_108_non_mul_after_mul"], tri)
        self.assertEqual({x["verdict"] for x in new}, {"C_spec_unclear"})
        self.assertEqual(len(new), 2)

    def test_triage_names_an_assertion_with_its_kind(self):
        tri = {"analyses": [{"failure": "Assertion CHK-001 (nnc_chk.sv a_CHK_001): 3 fails", "most_likely": "C_x"}]}
        self.assertEqual(closure.open_findings(["CHK-001"], tri), [{"failure": "CHK-001", "verdict": "C_x"}])

    def test_the_report_names_them(self):
        md = closure.to_markdown({"metric": "functional", "target": 90.0, "status": "target_unmet",
                                  "known_failures": [{"failure": "CHK-001", "verdict": "C_spec_unclear"}]})
        self.assertIn("did not stop the closure", md)
        self.assertIn("CHK-001 (C_spec_unclear)", md)


class OptionsTest(unittest.TestCase):
    def test_cover_takes_a_cost_cap(self):
        from nnc import cli
        args = cli.build_parser().parse_args(["cover", "c_pcpi_mul", "--metric", "functional", "--max-cost", "4"])
        o = cli._options(args)
        self.assertEqual(o.budget.limit, 4.0)
        self.assertIsNone(cli._options(cli.build_parser().parse_args(["cover", "x"])).budget)


if __name__ == "__main__":
    unittest.main()
