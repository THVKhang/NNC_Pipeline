"""ROADMAP 34.1: a long formal rerun split over CI jobs by check (formal-check --shard)."""
import json
import unittest
from pathlib import Path

from nnc import formal

REPO = Path(__file__).resolve().parents[1]


class ShardTest(unittest.TestCase):
    def test_every_check_in_exactly_one_shard(self):
        ids = [f"CHK-{i:03d}" for i in range(1, 14)]
        parts = [formal.shard(ids, i, 3) for i in range(3)]
        self.assertEqual(set().union(*parts), set(ids))
        self.assertEqual(sum(len(p) for p in parts), len(ids))
        self.assertEqual(formal.shard(ids, 0, 2), {f"CHK-{i:03d}" for i in range(1, 14, 2)})
        self.assertEqual(formal.shard(ids, 0, 1), set(ids))
        for bad in ((2, 2), (-1, 2), (0, 0)):
            with self.assertRaises(ValueError):
                formal.shard(ids, *bad)

    def test_the_bounded_checks_of_uart_lite_wide_spread(self):
        rec = json.loads((REPO / "designs" / "uart_lite" / "work" / "formal.json").read_text(encoding="utf-8"))
        slow = {k for k, v in rec["checks"].items() if v["per_config"].get("wide") in ("BOUNDED", "VACUOUS")}
        a, b = formal.shard(rec["checks"], 0, 2), formal.shard(rec["checks"], 1, 2)
        self.assertLessEqual(abs(len(slow & a) - len(slow & b)), 1)

    def test_only_checks_recounts(self):
        res = {"depth": 20, "checks": {"CHK-001": {"status": "PROVEN"}, "CHK-002": {"status": "BOUNDED"},
                                       "CHK-003": {"status": "PROVEN"}},
               "by_status": {"PROVEN": 2, "BOUNDED": 1}, "configs": {"x": {}}}
        got = formal.only_checks(res, {"CHK-001", "CHK-003"})
        self.assertEqual(got["by_status"], {"PROVEN": 2})
        self.assertEqual(sorted(got["checks"]), ["CHK-001", "CHK-003"])
        self.assertEqual(got["depth"], 20)
        self.assertNotIn("configs", got)
        fails, _ = formal.compare_recorded(got, got)
        self.assertEqual(fails, [])

    def test_cli_option(self):
        from nnc import cli
        a = cli.build_parser().parse_args(["formal-check", "uart_lite", "--config", "wide", "--shard", "2/2"])
        self.assertEqual(a.shard, "2/2")


if __name__ == "__main__":
    unittest.main()
