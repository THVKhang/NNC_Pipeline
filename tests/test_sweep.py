"""ROADMAP 32: the parameter sweep (other configurations to simulate), no agent."""
import json
import tempfile
import unittest
from pathlib import Path

from nnc import readable, sweep

REPO = Path(__file__).resolve().parents[1]


def contract(*rows):
    return {"interface": {"parameters": [{"name": n, "default": d, "legal": l} for n, d, l in rows]}}


class RtlBoundsTest(unittest.TestCase):
    def rtl(self, text):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        p = Path(t.name) / "m.sv"
        p.write_text(text, encoding="utf-8")
        return [p]

    def test_assertions_state_what_is_legal(self):
        f = self.rtl('module m #(parameter int W = 4, parameter int D = 8) ();\n'
                     '  `ASSERT_INIT(w_ok, W > 0, "at least one bit")\n'
                     '  initial assert (D >= 2 && D <= 64) else $fatal(1, "depth");\nendmodule\n')
        self.assertEqual({k: v for k, v in sweep.rtl_bounds(f, "W").items() if k != "why"}, {"min": 1})
        self.assertEqual({k: v for k, v in sweep.rtl_bounds(f, "D").items() if k != "why"}, {"min": 2, "max": 64})
        self.assertTrue(sweep.rtl_bounds(f, "W")["why"][0].startswith("m.sv: `ASSERT_INIT"))

    def test_an_error_branch_states_what_is_not(self):
        f = self.rtl("module m #(parameter int W = 4) ();\n  if (W < 2) begin : g_bad\n    $error(\"W\");\n  end\n"
                     "  if (16 < W) $fatal(1, \"too wide\");\nendmodule\n")
        self.assertEqual({k: v for k, v in sweep.rtl_bounds(f, "W").items() if k != "why"}, {"min": 2, "max": 16})

    def test_bare_name_means_not_zero_and_one_bit_type(self):
        # cc_rr_arb_tree (phase 35): `ASSERT_INIT(numin_0, NumIn, ..)` and `parameter bit LockIn = 1'b0`
        f = self.rtl("module m #(parameter int unsigned NumIn = 64, parameter bit LockIn = 1'b0,\n"
                     "  parameter logic [1:0] Mode = 2'd0, parameter int W = 2) ();\n"
                     '  `ASSERT_INIT(numin_0, NumIn, "Input must be at least one element wide.")\n'
                     '  `ASSERT_INIT(lockin_and_w, !(LockIn && W),\n               "not together")\nendmodule\n')
        self.assertEqual({k: v for k, v in sweep.rtl_bounds(f, "NumIn").items() if k != "why"}, {"min": 1})
        self.assertEqual(sweep.rtl_bounds(f, "W"), {"why": []})          # inside a negation: no bound
        self.assertIn("parameter bit LockIn = 1'b0", sweep.bit_declaration(f, "LockIn"))
        self.assertIsNone(sweep.bit_declaration(f, "Mode"))           # a range: not one bit
        self.assertIsNone(sweep.bit_declaration(f, "W"))
        c = contract(("NumIn", "64", ""), ("LockIn", "0", ""), ("Mode", "0", ""), ("W", "2", ""))
        p = sweep.propose(c, f, limit=10)
        self.assertEqual([c["params"] for c in p["configs"][1:]], [{"NumIn": 1}, {"NumIn": 129}, {"LockIn": 1}])
        self.assertIn("one-bit type", p["configs"][3]["note"])
        self.assertEqual({x["name"] for x in p["not_swept"]}, {"Mode", "W"})

    def test_comments_and_other_names_say_nothing(self):
        f = self.rtl("module m #(parameter int W = 4) ();\n  // `ASSERT_INIT(x, W > 3, \"\")\n"
                     "  `ASSERT_INIT(y, WW > 3, \"\")\n  initial assert (W > 1 || W == 0);\nendmodule\n")
        self.assertEqual(sweep.rtl_bounds(f, "W"), {"why": []})


class ProposeTest(unittest.TestCase):
    def test_values_from_the_specification(self):
        p = sweep.propose(contract(("A", "8", "1 to 32"), ("B", "32", "Minimum 1, no upper limit"),
                                   ("C", "0", "0 or 1"), ("D", "8", "Power of 2, minimum 2")), [], limit=10)
        got = {(c["params"] and next(iter(c["params"].items()))) for c in p["configs"][1:]}
        self.assertEqual(got, {("A", 1), ("A", 32), ("B", 1), ("B", 65), ("C", 1), ("D", 2), ("D", 16)})
        self.assertEqual(p["configs"][0], {"name": "base", "note": "the default configuration"})
        self.assertTrue(all(s["source"] == "specification" for s in p["swept"]))

    def test_far_maximum_is_not_taken(self):
        p = sweep.propose(contract(("K", "4", "4 to 65535")), [])
        self.assertEqual([c["params"] for c in p["configs"][1:]], [{"K": 9}])     # the default is the minimum

    def test_nothing_legal_nothing_swept(self):
        # c_trip_counter: the documentation gives no width, the RTL checks none: the flow does not guess
        c = json.loads((REPO / "designs" / "c_trip_counter" / "work" / "contract.json").read_text(encoding="utf-8"))
        p = sweep.propose(c, sorted((REPO / "designs" / "c_trip_counter" / "rtl").glob("*.sv")))
        self.assertEqual(len(p["configs"]), 1)
        self.assertEqual([x["name"] for x in p["not_swept"]], ["Width"])

    def test_c_lzc_from_the_rtl_check(self):
        root = REPO / "designs" / "c_lzc"
        c = json.loads((root / "work" / "contract.json").read_text(encoding="utf-8"))
        p = sweep.propose(c, sorted((root / "rtl").glob("*.sv")))
        self.assertEqual([c["params"] for c in p["configs"][1:]], [{"Width": 1}, {"Width": 5}])
        self.assertIn("ASSERT_INIT(width_0, Width > 0", p["configs"][1]["note"])
        self.assertEqual({s["source"] for s in p["swept"]}, {"RTL"})

    def test_limit_and_derived(self):
        rows = [(f"P{i}", "4", "1 to 8") for i in range(4)]
        c = contract(*rows)
        c["interface"]["parameters"].append({"name": "L", "default": "Derived", "legal": "", "derived": "P0 + 1"})
        p = sweep.propose(c, [], limit=3)
        self.assertEqual(len(p["configs"]), 4)
        self.assertTrue(any("over the limit" in x["why"] for x in p["not_swept"]))
        self.assertNotIn("L", {x["name"] for x in p["not_swept"]})

    def test_write_never_replaces_a_run_set(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            prop = sweep.propose(contract(("A", "8", "1 to 32")), [])
            path = sweep.write(root, prop)
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual([c["name"] for c in doc["configs"]], ["base", "A_1", "A_32"])
            with self.assertRaises(FileExistsError):
                sweep.write(root, prop)


class PortWidthTest(unittest.TestCase):
    """Another parameter value changes the width of ports the interface wrote as numbers (nnc adapt)."""

    def contract(self):
        return {"top": "m", "interface": {"parameters": [{"name": "W", "default": "2", "legal": ""}],
                                          "clock": "nnc_clk", "reset": None,
                                          "ports": [{"name": "nnc_clk", "direction": "input", "width": "1",
                                                     "virtual": True},
                                                    {"name": "a", "direction": "input", "width": "2"},
                                                    {"name": "b", "direction": "output", "width": "W"},
                                                    {"name": "c", "direction": "output", "width": "1"}]}}

    def test_only_literal_widths_change(self):
        from nnc import sim
        c = self.contract()
        self.assertEqual(sim.literal_width_ports(c), ["a", "c"])
        self.assertEqual(sim.changed_widths(c, {"a": 5, "b": 5, "c": 1}), {"a": 5})   # b follows W already
        r = sim.resized(c, {"a": 5})
        self.assertEqual([p["width"] for p in r["interface"]["ports"]], ["1", "5", "W", "1"])
        self.assertEqual(c["interface"]["ports"][1]["width"], "2")                    # the contract is not changed
        self.assertIs(sim.resized(c, {}), c)
        self.assertIn("[4:0]", sim.tb_top(r, []))

    def test_checkers_written_for_fixed_widths(self):
        from nnc import sim
        text = ("module nnc_chk_x #(parameter int W = 2) (\n  input logic nnc_clk,\n  input logic [1:0] a,\n"
                "  input logic [W-1:0] b\n);\n  a_CHK_001: assert property (@(posedge nnc_clk) a != 2'b11);\n"
                "  // CHK-002\nendmodule\n")
        self.assertEqual(sim.checker_port_widths(text), {"nnc_clk": 1, "a": 2, "b": None})
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "nnc_chk_x.sv"
            f.write_text(text, encoding="utf-8")
            stale = sim.fixed_width_checks([f], {"a": 5})
            self.assertEqual(sorted(stale), ["CHK-001", "CHK-002"])
            self.assertIn("a declared 2 bit(s), 5 here", stale["CHK-001"])
            self.assertEqual(sim.fixed_width_checks([f], {"b": 5}), {})                # b follows the parameter
            self.assertEqual(sim.fixed_width_checks([f], {"a": 2}), {})

    def test_kit_of_a_resized_configuration_has_its_own_test_bench(self):
        from nnc import sim
        runs = [{"label": "base.s1", "config": "base", "seed": 1, "params": {"W": 2}, "opts": {}},
                {"label": "W_5.s1", "config": "W_5", "seed": 1, "params": {"W": 5}, "opts": {},
                 "port_widths": {"a": 5}}]
        out = sim.config_kit_files(self.contract(), [], [], [], runs, "base.s1")
        self.assertIn("[4:0]", out["sim/configs/W_5/nnc_tb_top.sv"])
        self.assertIn("$(CURDIR)/nnc_tb_top.sv", out["sim/configs/W_5/Makefile.cocotb"])
        self.assertIn('"width": "5"', out["sim/configs/W_5/nnc_interface.json"])

    def test_the_committed_c_lzc_run_set(self):
        res = json.loads((REPO / "designs" / "c_lzc" / "work" / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(res["integration"]["port_widths"], {"Width_1": {"in_i": 1}, "Width_5": {"in_i": 5, "cnt_o": 3}})
        self.assertEqual(sweep.fixed_width_checks(res), {"Width_1.s1": ["CHK-001", "CHK-002", "CHK-003", "CHK-004"],
                                                         "Width_5.s1": ["CHK-001", "CHK-002", "CHK-003", "CHK-004"]})
        for a in res["assertions"].values():                  # no evidence counted from the stale checkers
            self.assertEqual(list(a["runs"]), ["base.s1"])


class ConfigOnlyTest(unittest.TestCase):
    def test_a_test_failing_only_in_another_configuration(self):
        res = {"tests": [{"name": "t_a", "runs": {"base.s1": "pass", "W_5.s1": "fail"}},
                         {"name": "t_b", "runs": {"base.s1": "fail", "W_5.s1": "fail"}},
                         {"name": "t_c", "runs": {"base.s1": "pass", "W_5.s1": "pass"}}],
               "run_set": {"primary": "base.s1", "runs": [{"label": "base.s1", "overrides": {}},
                                                          {"label": "W_5.s1", "overrides": {"W": 5}, "note": "n"}]}}
        got = sweep.config_only_failures(res)
        self.assertEqual(got, [{"test": "t_a", "failed_in": ["W_5.s1"], "params": {"W_5.s1": {"W": 5}},
                                "notes": {"W_5.s1": "n"}}])
        lines = readable.untested_lines({"config_only": got})
        self.assertIn("t_a passes in the default configuration and fails in W_5.s1 (W=5)", lines[0][0])
        self.assertEqual(sweep.config_only_failures({"tests": []}), [])

    def test_hint_when_only_the_default_ran(self):
        lines = readable.untested_lines({"sweep": [{"name": "Width", "value": 1, "source": "RTL"},
                                                   {"name": "Width", "value": 5, "source": "RTL"}]})
        self.assertIn("Width=1, Width=5", lines[0][0])
        self.assertIn("--sweep --write", lines[0][0])


if __name__ == "__main__":
    unittest.main()
