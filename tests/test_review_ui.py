"""Phase 27 (gate review in the dashboard) and phase 28 (readable results: spec check, failures, coverage,
summary, waveforms)."""
import json
import shutil
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

from nnc import readable, ui
from nnc.project import Design
from tests.test_autorun import make_inbox
from tests.test_ui import ServerTest as _UiServerTest


class ServerTest(unittest.TestCase):
    """The server of tests/test_ui.py without its tests."""
    setUp, tearDown, req = _UiServerTest.setUp, _UiServerTest.tearDown, _UiServerTest.req

REPO = Path(__file__).resolve().parents[1]
VCD = """$timescale 1ns $end
$var integer 32 t smt_step $end
$scope module top $end
$var wire 1 a i_clk $end
$var wire 4 b o_cnt $end
$scope module sub $end
$var wire 1 c deep $end
$upscope $end
$upscope $end
$enddefinitions $end
#0
b0 t
0a
b0000 b
#5
1a
#10
b1 t
0a
b0011 b
#20
b10 t
b1111 b
"""


class GateReviewTest(ServerTest):
    def setUp(self):
        super().setUp()
        self.d = Design.init(self.root / "designs" / "m_x")
        for f in ("rules.json", "contract.json"):     # a real G1 / G2 artifact (c_uart, one open question)
            shutil.copyfile(REPO / "designs" / "c_uart" / "work" / f, self.d.work / f)

    def post(self, path, **fields):
        body = urllib.parse.urlencode(fields, doseq=True).encode()
        st, h, _ = self.req("POST", path, body=body,
                            headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(st, 303)
        return urllib.parse.unquote(h["Location"])

    def test_answer_an_open_question(self):
        loc = self.post("/d/m_x/answer", number="1", text="The new word is dropped.", by="")
        self.assertIn("error", loc)
        loc = self.post("/d/m_x/answer", number="1", text="The new word is dropped.", by="A Designer")
        self.assertIn("decision recorded for question 1", loc)
        q = json.loads((self.d.work / "rules.json").read_text(encoding="utf-8"))["questions"][0]
        self.assertEqual((q["decision"]["answer"], q["decision"]["by"]), ("The new word is dropped.", "A Designer"))
        self.assertIn("The new word is dropped.", (self.d.work / "rules.md").read_text(encoding="utf-8"))
        st, _h, page = self.req("GET", "/d/m_x/gate/G1_rules")
        self.assertIn("Decided by A Designer", page)

    def test_test_plan(self):
        ids = [c["id"] for c in json.loads((self.d.work / "contract.json").read_text(encoding="utf-8"))["checks"]]
        self.assertIn("error", self.post("/d/m_x/plan", check=ids[:2], by="A Designer", reason=""))
        self.assertIn("error", self.post("/d/m_x/plan", check=[], by="A Designer", reason="x"))
        loc = self.post("/d/m_x/plan", check=ids[:2], by="A Designer", reason="the rest is for later")
        self.assertIn(f"2 of {len(ids)} checks", loc)
        sel = json.loads((self.d.work / "contract.json").read_text(encoding="utf-8"))["selection"]
        self.assertEqual((sel["mode"], sel["checks"], sel["by"]), ("selected", sorted(ids[:2]), "A Designer"))
        self.post("/d/m_x/plan", check=ids, by="A Designer", reason="")
        sel = json.loads((self.d.work / "contract.json").read_text(encoding="utf-8"))["selection"]
        self.assertEqual(sel["mode"], "all")
        st, _h, page = self.req("GET", "/d/m_x/gate/G2_contract")
        self.assertEqual(page.count('name="check"'), len(ids))

    def test_approve_needs_a_name_and_a_note(self):
        self.assertIn("error", self.post("/d/m_x/approve/G1_rules", by="", note="read it"))
        self.assertIn("error", self.post("/d/m_x/approve/G1_rules", by="A Designer", note=""))
        self.assertIn("error", self.post("/d/m_x/approve/G2_contract", by="A Designer", note="ok"))  # G1 first
        loc = self.post("/d/m_x/approve/G1_rules", by="A Designer", note="read rules.md")
        self.assertIn("G1_rules: APPROVED", loc)
        rec = json.loads(self.d.state_path.read_text(encoding="utf-8"))["gates"]["G1_rules"]
        self.assertEqual(rec["by"], "A Designer")
        self.assertTrue(rec["note"].startswith("read rules.md") and ui.WEB_NOTE in rec["note"])
        # an answer changes rules.json: the approval goes STALE and the page says what changed
        self.post("/d/m_x/answer", number="1", text="x", by="A Designer")
        st, _h, page = self.req("GET", "/d/m_x/gate/G1_rules")
        self.assertIn("STALE", page)
        self.assertIn("work/rules.json", page)
        self.assertIn("revoked", self.post("/d/m_x/revoke/G1_rules"))
        self.assertNotIn("G1_rules", json.loads(self.d.state_path.read_text(encoding="utf-8"))["gates"])

    def test_g4_needs_the_designer_confirmation(self):
        with mock.patch.object(Design, "approve") as ap:
            self.assertIn("error", self.post("/d/m_x/approve/G4_signoff", by="A Designer", note="ok"))
            ap.assert_not_called()
        st, _h, page = self.req("GET", "/d/m_x/gate/G4_signoff")
        self.assertIn("BLOCKED", page)                   # G3 is not approved: no sign-off form at all
        self.assertNotIn('name="confirm"', page)
        with mock.patch.object(Design, "status", return_value=[
                mock.Mock(gate=g, state="APPROVED" if g != "G4_signoff" else "PENDING", detail="")
                for g in ("G1_rules", "G2_contract", "G3_verif_sources", "G4_signoff")]):
            page = ui.gate_page(self.db, "m_x", "G4_signoff").decode("utf-8")
        self.assertIn('name="confirm"', page)
        self.assertIn("sign-off of a hardware designer", page)
        self.assertIn("an assistant never", page)

    def test_no_decision_while_running(self):
        with mock.patch.object(self.db, "running", return_value=True):
            self.assertIn("is running", self.post("/d/m_x/answer", number="1", text="x", by="A"))
            self.assertIn("is running", self.post("/d/m_x/approve/G1_rules", by="A", note="n"))
        self.assertNotIn("decision", json.loads((self.d.work / "rules.json").read_text(encoding="utf-8"))
                         ["questions"][0])

    def test_design_page_links_the_gates(self):
        st, _h, page = self.req("GET", "/d/m_x")
        self.assertIn('href="/d/m_x/gate/G1_rules"', page)
        self.assertEqual(self.req("GET", "/d/m_x/gate/NOPE")[0], 404)


class ReadableTest(unittest.TestCase):
    def test_summary(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "work").mkdir()
            (root / "work" / "report.json").write_text(json.dumps({
                "simulation": {"tests": {"pass": 24, "fail": 1}}, "checks": {"by_status": {"PASS": 20, "FAIL": 2}},
                "formal": {"by_status": {"PROVEN": 6, "TIMEOUT": 1}}, "mutation": {"score": 91.5},
                "unreviewed_gates": ["G1_rules"], "gates": [{"gate": "G4_signoff", "state": "BLOCKED"}]}),
                encoding="utf-8")
            (root / "work" / "results.json").write_text(json.dumps(
                {"coverage": {"metrics": {"line": {"percent": 98.0}}}}), encoding="utf-8")
            s = readable.summary(root)
        for part in ("24/25 tests pass, 1 fail", "20 of 22 checks pass, 2 fail", "6 properties proven, 1 timed out",
                     "coverage line 98 %", "mutation score 91.5 %", "UNREVIEWED", "Not signed off"):
            self.assertIn(part, s["en"])
        for part in ("24/25 test qua", "20/22 check đạt", "6 tính chất được chứng minh, 1 hết giờ", "Chưa ký G4"):
            self.assertIn(part, s["vi"])

    def test_summary_matches_the_committed_numbers(self):
        rep = json.loads((REPO / "designs" / "sync_fifo" / "work" / "report.json").read_text(encoding="utf-8"))
        t = rep["simulation"]["tests"]
        s = readable.summary(REPO / "designs" / "sync_fifo")["en"]
        self.assertIn(f"{t['pass']}/{sum(t.values())} tests pass", s)
        self.assertIn(f"{rep['formal']['by_status']['PROVEN']} properties proven", s)

    def test_failures_of_a_design_with_known_bugs(self):
        items = readable.failures(REPO / "designs" / "ahb2axi_bridge")
        by = {f["check"]: f for f in items}
        f = by["CHK-021"]
        self.assertEqual(f["cause"], "A_rtl_wrong")
        self.assertEqual(f["cause_text"], ("RTL error", "lỗi RTL"))
        self.assertTrue(f["tests"] and f["rules"])
        self.assertTrue(any(r["quotes"] for r in f["rules"]))       # the sentences of the specification
        tests = json.loads((REPO / "designs" / "ahb2axi_bridge" / "work" / "results.json").read_text(
            encoding="utf-8"))["tests"]
        failing = {t["name"] for t in tests if t["status"] != "pass"}
        self.assertEqual({t["name"] for f in items for t in f["tests"]}, failing)   # every failing test shown
        self.assertIn("test_regression_random", {t["name"] for t in by["–"]["tests"]})  # names no check
        self.assertNotIn("CHK-003", by)                              # passes in simulation, proven

    def test_coverage_gaps(self):
        g = readable.coverage_gaps(REPO / "designs" / "ahb2axi_bridge")
        self.assertTrue(g["uncovered"])
        self.assertTrue(all(u["rtl"] and u["rtl"].startswith(("rtl/", "verif/")) for u in g["uncovered"]))
        self.assertTrue(g["proven"].get("branches"))

    def test_vcd(self):
        v = readable.parse_vcd(VCD)
        self.assertEqual([s["name"] for s in v["signals"]], ["i_clk", "o_cnt"])     # top scope only
        self.assertEqual((v["unit"], v["end"]), (10, 20))
        cnt = v["signals"][1]
        self.assertEqual(cnt["changes"], [(0, "0000"), (10, "0011"), (20, "1111")])
        svg = readable.vcd_svg(v, step=1)
        self.assertTrue(svg.startswith("<svg") and svg.endswith("</svg>"))
        self.assertIn('class="hit"', svg)
        self.assertIn(">3<", svg)                                   # the bus value
        self.assertIn("o_cnt[3:0]", svg)

    def test_spec_check_compares_the_ports(self):
        spec = REPO / "designs" / "sync_fifo" / "spec" / "SyncFIFO_Design_Specification.md"
        intake = json.loads((REPO / "designs" / "sync_fifo" / "work" / "intake.json").read_text(encoding="utf-8"))
        ports = [p["name"] for p in intake["ports"]]
        ok = readable.spec_check(spec, "m_vlsit_sfifo_top", ports)
        self.assertTrue(ok["port_match"])
        bad = readable.spec_check(spec, "m_vlsit_sfifo_top", ports[1:] + ["i_extra"])
        self.assertFalse(bad["port_match"])
        msgs = " ".join(f["message"] for f in bad["findings"])
        self.assertIn(ports[0], msgs)
        self.assertIn("i_extra", msgs)


class NotVerifiedTest(unittest.TestCase):
    """ROADMAP 31: what the specification never names, and inputs no test changed."""

    def test_trip_counter_clear_input(self):
        root = REPO / "designs" / "c_trip_counter"
        u = readable.untested(root)
        self.assertEqual([p["name"] for p in u["spec"]["ports"]], ["clr_i"])   # clk_i, rst_ni: clock and reset
        self.assertEqual([(p["name"], p["why"], p["ran"]) for p in u["spec"]["parameters"]],
                         [("Width", ["not named", "no legal values"], [4])])
        self.assertEqual([(i["name"], i["constant"]) for i in u["inputs"]], [("clr_i", True)])
        text = " ".join(en for en, _vi in readable.untested_lines(u))
        self.assertIn("clr_i kept one value in every test", text)

    def test_lzc_width_has_no_legal_values(self):
        u = readable.untested(REPO / "designs" / "c_lzc")
        self.assertEqual(u["spec"]["ports"], [])
        self.assertEqual([(p["name"], p["why"]) for p in u["spec"]["parameters"]],
                         [("Width", ["no legal values"])])                  # Mode: an enum, its values are its type

    def test_a_complete_specification_has_no_gap(self):
        u = readable.untested(REPO / "designs" / "sync_fifo")
        self.assertEqual(u["spec"], {"ports": [], "parameters": []})
        self.assertEqual(readable.untested_lines(u), [])

    def test_bus_ports_are_named_by_their_protocol_signal(self):
        self.assertTrue(readable._port_named("s_axil_awaddr", "the AWADDR channel"))
        self.assertTrue(readable._port_named("i_wr_en", "when wr_en is high"))
        self.assertFalse(readable._port_named("clr_i", "the counter clears itself"))

    def test_held_and_partial_inputs(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "rtl").mkdir()
            (root / "rtl" / "m.sv").write_text("module m(input a, input [3:0] b, input c);\nendmodule\n",
                                               encoding="utf-8")
            intake = {"collect": {"top": "m", "files": ["rtl/m.sv"]},
                      "ports": [{"name": n, "direction": "input", "width": w} for n, w in (("a", 1), ("b", 4), ("c", 1))],
                      "structure": {"clocks": {"c": {}}}}
            unc = [{"metric": "toggle", "file": "m.sv", "line": 1, "what": "a", "points": 2},
                   {"metric": "toggle", "file": "m.sv", "line": 1, "what": "b", "points": 3},
                   {"metric": "toggle", "file": "m.sv", "line": 1, "what": "c", "points": 2},
                   {"metric": "line", "file": "m.sv", "line": 1, "what": "", "points": 1}]
            res = {"coverage": {"metrics": {"toggle": {}}, "uncovered": unc}}
            got = readable.constant_inputs(root, res, intake)
            self.assertEqual([(i["name"], i["missed"], i["of"], i["constant"]) for i in got],
                             [("a", 2, 2, True), ("b", 3, 8, False)])           # c is a clock
            unc[0]["points"] = 6                       # counted once per configuration: the count is not known
            self.assertEqual(readable.constant_inputs(root, res, intake)[0]["missed"], None)
            self.assertIsNone(readable.constant_inputs(root, {"coverage": {"metrics": {}}}, intake))

    def test_report_summary_and_page(self):
        from nnc import report
        lines = report._untested_section(readable.untested(REPO / "designs" / "c_trip_counter"))
        self.assertEqual(lines[0], "## Not verified: gaps of the specification and of the tests")
        self.assertIn("clr_i", "\n".join(lines))
        self.assertIn("Not verified: 3 item(s)", readable.summary(REPO / "designs" / "c_trip_counter")["en"])
        db = ui.Dashboard(REPO / "designs", REPO / "inbox")
        page = ui.design_page(db, "c_trip_counter").decode("utf-8")
        self.assertIn("<h2>Not verified</h2>", page)
        self.assertIn("chưa được kiểm", page)
        self.assertNotIn("<h2>Not verified</h2>", ui.design_page(db, "sync_fifo").decode("utf-8"))

    def test_spec_check_names_the_gaps(self):
        root = REPO / "designs" / "c_trip_counter"
        intake = json.loads((root / "work" / "intake.json").read_text(encoding="utf-8"))
        res = readable.spec_check(root / "spec" / "c_trip_counter_Design_Specification.md", "cc_trip_counter",
                                  [p["name"] for p in intake["ports"]], intake["parameters"],
                                  readable.clock_reset(intake))
        self.assertEqual([p["name"] for p in res["gaps"]["ports"]], ["clr_i"])
        self.assertTrue(any("clr_i" in f["message"] and f["severity"] == "warning" for f in res["findings"]))


class ResultPagesTest(unittest.TestCase):
    def test_pages_of_the_committed_designs(self):
        db = ui.Dashboard(REPO / "designs", REPO / "inbox")
        page = ui.failures_page(db, "ahb2axi_bridge").decode("utf-8")
        self.assertIn("CHK-021", page)
        self.assertIn("RTL error", page)
        page = ui.coverage_page(db, "ahb2axi_bridge").decode("utf-8")
        self.assertIn("Not reached", page)
        self.assertIn("UNR", page)
        self.assertIn("?hl=", page)
        page = ui.design_page(db, "sync_fifo").decode("utf-8")
        self.assertIn("tests pass", page)
        self.assertIn("test qua", page)
        self.assertIn('href="/d/sync_fifo/coverage"', page)

    def test_wave_and_source_pages(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "designs"
            d = Design.init(root / "m_x")
            (d.work / "formal").mkdir()
            (d.work / "formal" / "CHK-001_base.vcd").write_text(VCD, encoding="utf-8")
            (d.work / "formal.json").write_text(json.dumps({"checks": {"CHK-001": {"cex_step": 1}}}),
                                                encoding="utf-8")
            (d.root / "rtl" / "m_x.sv").write_text("module m_x;\n  wire a;\nendmodule\n", encoding="utf-8")
            db = ui.Dashboard(root, Path(t) / "inbox")
            page = ui.wave_page(db, "m_x", "CHK-001_base").decode("utf-8")
            self.assertIn("<svg", page)
            self.assertIn("at step 1", page)
            for bad in ("../x", "CHK-001_base.vcd", "nope"):
                with self.assertRaises(FileNotFoundError):
                    ui.wave_page(db, "m_x", bad)
            page = ui.file_page(db, "m_x", "rtl/m_x.sv", 2).decode("utf-8")
            self.assertIn('<tr id="L2" class=hl>', page)

    def test_inbox_page_shows_the_spec_check(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "designs").mkdir()
            make_inbox(root, "a1")
            db = ui.Dashboard(root / "designs", root / "inbox")
            page = ui.design_page(db, "a1").decode("utf-8")
            self.assertIn("Specification check (no agent)", page)
            self.assertTrue((root / "inbox" / "a1" / ".spec_check.json").is_file())


if __name__ == "__main__":
    unittest.main()
