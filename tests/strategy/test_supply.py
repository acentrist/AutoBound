"""Material feasibility and identity controls on the archived W1 trajectories."""

import csv
import unittest
from collections import Counter
from typing import ClassVar

from autobound.catalog import analyze
from autobound.strategy import supply
from autobound.workspace import PROJECT

BASE = PROJECT / "output/stage1-27477013"
STUDY = BASE / "supply-27477013-58d826179c22"


def read_table(name):
    with (STUDY / (name + ".csv")).open("r", encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


class Limits(unittest.TestCase):
    def test_body_is_not_its_own_signature_donor(self):
        counts = Counter(A_advanced=1, W_legendary=10)
        self.assertFalse(supply.capacity(counts)["one_elf_with_both"])
        counts.update(A_advanced=4)
        self.assertTrue(supply.capacity(counts)["one_elf_with_both"])
        self.assertEqual(supply.capacity(counts)["blind5_quake1_pairs"], 0)
        counts.update(A_advanced=1)
        self.assertEqual(supply.capacity(counts)["blind5_quake1_pairs"], 1)

    def test_joint_exact_budget(self):
        self.assertEqual(sum(supply.BILL.values()), 101)
        counts = Counter(supply.BILL)
        self.assertEqual(
            supply.capacity(counts),
            {"one_elf_with_both": 1, "blind5_quake1_pairs": 7, "five_prisms": 1, "all_101": 1},
        )
        counts.update(W_prism=20)
        counts.subtract(D_prism=1)
        self.assertFalse(supply.capacity(counts)["all_101"])
        self.assertFalse(supply.capacity(counts)["five_prisms"])

    def test_transfer_keeps_only_signature(self):
        unit = {
            "id": 4,
            "symbol": "W",
            "level": 10,
            "grade": "prism",
            "owner": "W09",
            "imprints": [{"id": "transfer", "level": 1}, {"id": "overlord", "level": 5}],
            "traits": [{"id": "12", "value": "+2"}],
        }
        signs = {"W": {"prism": "majesty"}, "M": {"normal": "transfer"}, "D": {"prism": "overlord"}}
        point = supply.handoff(unit, signs)
        self.assertEqual(point["signature"], "majesty")
        self.assertEqual(point["projected_gain"], 16)
        self.assertEqual(point["from_imprints"], 10)

    def test_missing_or_insufficient_inputs(self):
        with self.assertRaisesRegex(ValueError, "W1 stream"):
            supply.load_archive(b"{}", BASE)
        with self.assertRaisesRegex(ValueError, "one accepted source"):
            supply.generate(out=BASE)
        with self.assertRaisesRegex(ValueError, "W1 start"):
            supply.track("granted", {}, {"fixture": "granted"}, [])

    def test_options_occupy_paid_slots_and_require_the_previous_donor(self):
        row = {
            "wave": 8,
            "pre": {"slots": 7},
            "field": [{"owner": "W09", "grade": "prism"}],
            "steps": [
                {
                    "kind": "intake",
                    "phase": "field",
                    "action": "max",
                    "before": {"id": 6},
                    "victim": {"id": 8, "level": 1, "traits": [], "symbol": "D", "grade": "normal"},
                }
            ],
        }
        nxt = {
            "wave": 9,
            "spins": [{"ok": True, "before": {"coins": 400}, "balance": 100, "grid": "WWWDDDHMS"}],
        }
        window = {
            "wave": 9,
            "position": 1,
            "target": "W",
            "attributed": True,
            "doubled": True,
            "held": ["15", "04", "07", "12"],
            "named_ban": "A",
            "paid": 300,
            "origin": 2,
        }

        def points(**changes):
            return list(supply.screening(row, nxt, dict(window, **changes), 8))

        self.assertTrue(points()[0]["candidate"])
        self.assertEqual(points(attributed=False), [])
        self.assertEqual(points(held=["15", "04", "12"]), [])
        self.assertEqual(points(doubled=False), [])
        nxt["spins"][0]["grid"] = "JJJJDDDDD"
        self.assertFalse(points()[0]["candidate"])
        nxt["spins"][0]["grid"] = "WWWWWWAAS"
        self.assertFalse(points()[0]["candidate"])
        row["steps"][0]["victim"]["traits"] = [{"id": "32"}]
        self.assertEqual(points(), [])
        with self.assertRaisesRegex(ValueError, "payment"):
            points(paid=200)


class ConnectedStarts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = analyze.read(STUDY / "summary.json")
        cls.paths = {p["run"]: p for p in read_table("paths")}

    def test_replay(self):
        self.assertEqual(supply.replay(STUDY), STUDY)
        a = analyze.read(STUDY / "audit.json")
        self.assertEqual((a["checks"], a["failed"]), (838763, 0))

    def test_controls_excluded_and_reconcile_by_run(self):
        self.assertEqual(len(self.paths), 64)
        self.assertFalse(any(k.startswith(("control/", "empty/")) for k in self.paths))
        waves = read_table("waves")
        self.assertEqual(len(waves), 2106)
        self.assertEqual(sum(int(p["spins"]) for p in self.paths.values()), 6333)
        bodies = read_table("receipts")
        self.assertEqual(len(bodies), 9781)
        self.assertEqual(len({(v["run"], v["body_id"]) for v in bodies}), len(bodies))
        joined = Counter((v["run"], v["grade"]) for v in bodies)
        for run, p in self.paths.items():
            for k in supply.BILL:
                self.assertEqual(int(p[k]), joined[run, k])
        self.assertEqual(self.stats["prism_symbols"], {"W": 27, "S": 2, "M": 1})
        self.assertEqual(self.stats["meeting_combined_requirements"]["blind5_quake1_pairs"], 2)
        self.assertEqual(self.stats["meeting_combined_requirements"]["five_prisms"], 0)

    def test_follow_focus_to_horizon(self):
        self.assertEqual(self.stats["surviving_at_horizon"], ["focus/137", "focus/563"])
        for n, branch, drop, level, estimated in ((137, 9, 25, 1541, 538), (563, 7, 27, 1603, 564)):
            key = f"focus/{n}"
            row = self.paths[key]
            self.assertEqual(
                (row["last"], row["wins"], row["hp"], row["last_level"]), ("90", "90", "7", str(level))
            )
            self.assertEqual(self.paths[f"mixed/{n}"]["last"], str(drop))
            split = self.stats["first_difference"][str(n)]
            self.assertEqual(split["wave"], branch)
            self.assertTrue(split["same_spin_records"] and split["same_open"])
            self.assertEqual(split["focused"]["victim"], split["split"]["victim"])
            self.assertNotEqual(split["focused"]["recipient"], split["split"]["recipient"])
            self.assertEqual(
                self.stats["last_focus_leader_if_absorbed"][key]["projected_gain"], estimated
            )

    def test_replenishment_counts_and_switch_windows(self):
        for name, total, paid in (("focus", 113, 118), ("duelist", 3, 7)):
            paths = [self.paths[f"{name}/{n}"] for n in supply.SEEDS]
            self.assertEqual(sum(int(p["x2_from_reserve"]) for p in paths), paid)
            self.assertEqual(sum(int(p["new_matching_lv1_at_x2"]) for p in paths), total)
        opts = read_table("options")
        actual = [
            (p["run"], p["donor_id"], p["spin_wave"], p["actual_W_donor"])
            for p in opts
            if p["candidate"] == "True" and p["symbol"] == "D"
        ]
        self.assertEqual(actual, [("focus/137", "111", "27", "110"), ("focus/563", "632", "84", "630")])
        self.assertTrue(
            all(p["target"] == "W" for p in read_table("waves") if p["run"].startswith("focus/"))
        )

    def test_spare_receipt_allocation(self):
        by_run = self.stats["six_archer_budget"]
        receipts = read_table("receipts")
        for key, goal, n in (("focus/137", 85, 65), ("focus/563", 75, 60)):
            subset = [row for row in read_table("archers") if row["run"] == key]
            actual = [row for row in receipts if row["run"] == key]
            position = {int(row["body_id"]): ix for ix, row in enumerate(actual)}
            spent = [int(row["input"]) for row in subset]
            plan = by_run[key]
            self.assertEqual((len(spent), len(set(spent)), plan["input_count"]), (n, n, n))
            self.assertEqual([position[u] for u in spent], sorted(position[u] for u in spent))
            self.assertFalse(set(spent).intersection(plan["excluded_ids"]))
            self.assertEqual(
                (plan["all_six_by"], plan["ready_count"], plan["paid_slots_with_carry_and_one_reserve"]),
                (goal, 6, 8),
            )
            self.assertEqual(Counter(p["operation"] for p in subset)["bash"], 30)
            self.assertEqual(Counter(p["operation"] for p in subset)["earthquake"], 6)
            for a in plan["recipients"]:
                self.assertGreaterEqual(a["level"], {"advanced": 14, "rare": 18}[a["grade"]])
                self.assertEqual((a["bash"], a["earthquake"]), (5, 1))
                self.assertFalse(a["grade"] == "advanced" and a["blind"])

    def test_no_spending_early_or_reserved_donors(self):
        from autobound.strategy import bridge

        signs = {
            "W": {"normal": "brace", "advanced": "bash", "legendary": "earthquake", "prism": "majesty"},
            "A": {"advanced": "blind"},
        }
        catalog = {
            "signature_queries": signs,
            "constants": {
                "evolution": {"rankThresholds": {"advanced": {"3": 14}}},
                "imprint": {"slots": {"advanced": 2, "rare": 3}},
            },
        }

        def receipt(i, s, g):
            return {"id": i, "level": 1, "traits": [], "imprints": [], "symbol": s, "grade": g}

        incoming = [
            receipt(1, "W", "prism"),
            receipt(2, "W", "legendary"),
            receipt(3, "A", "advanced"),
            receipt(4, "W", "advanced"),
            receipt(5, "W", "normal"),
            receipt(6, "W", "legendary"),
        ]
        run = {
            "limit": 8,
            "rows": [{"wave": 1, "reserve": 6, "spins": [{"ok": True, "joined": incoming}]}],
        }
        plan, ledger = bridge.allocate(run, catalog)
        self.assertEqual([e["input"] for e in ledger], [3, 4])
        self.assertEqual((plan["ready_count"], plan["all_six_by"]), (0, None))
        self.assertEqual(plan["excluded_ids"], [6])


class BanChoices(unittest.TestCase):
    weights: ClassVar[dict[str, float]] = {"W": 0.2, "A": 0.2, "S": 0.2, "M": 0.15, "H": 0.15, "D": 0.10}

    def test_equal_weight_is_specific_to_S(self):
        from autobound.strategy import bans

        forced = [(1, "W"), (2, "W"), (3, "W")]
        estimates = {k: bans.direct(self.weights, k, 0, forced) for k in "ASMH"}
        self.assertAlmostEqual(estimates["A"]["p_match"], 4 / 13)
        self.assertEqual(estimates["A"]["p_direct"], estimates["S"]["p_direct"])
        self.assertEqual(estimates["A"]["expected_A_lines"], 0)
        self.assertAlmostEqual(estimates["S"]["expected_A_lines"], 2 * (3 / 13) ** 3)
        for k in "MH":
            self.assertAlmostEqual(estimates[k]["p_match"], 16 / 55)
            self.assertLess(estimates[k]["p_direct"], estimates["S"]["p_direct"])
        with self.assertRaisesRegex(ValueError, "fixed"):
            bans.direct(self.weights, "S", 0, [(1, "W"), (1, "W"), (3, "W")])

    def test_direct_line_sum_against_exact_enumeration(self):
        import itertools
        import math

        from autobound.mechanics import rules
        from autobound.strategy import bans

        j = 0.015
        calc = bans.direct(self.weights, "S", j, [(1, "W"), (2, "W"), (3, "W"), (4, "J")])
        # After W Crown and an S ban, H, M and D are a single off-target outcome for this check.
        mass = {"W": (1 - j) * 4 / 13, "A": (1 - j) * 3 / 13, "H": (1 - j) * 6 / 13, "J": j}
        direct = total = 0
        for cells in itertools.product(mass, repeat=5):
            weight = math.prod(mass[t] for t in cells)
            lines, jackpot = rules.evaluate("WWWJ" + "".join(cells))
            total += weight * sum(sym == "A" for sym in lines.values())
            direct += weight * jackpot
        self.assertAlmostEqual(calc["p_direct"], direct)
        self.assertAlmostEqual(calc["expected_A_lines"], total)

    def test_distinct_initial_and_later_receipts(self):
        rows = read_table("bans")
        self.assertEqual(len(rows), 118)
        denied = [v for v in rows if v["actual_ban"] == "A"]
        self.assertEqual(len(denied), 100)
        self.assertTrue(all("A" not in v["actual_first_board"] for v in denied))
        self.assertEqual(sum(int(v["actual_total_A"]) for v in denied), 16)
        self.assertEqual(sum(v["alternative"] == "S" for v in denied), 78)
        self.assertEqual(sum(v["lighter_ban"] in ("H", "M") for v in denied), 22)
        total = 0
        for r in denied:
            self.assertIn(r["alternative"] or r["lighter_ban"], r["grid"])
            if r["alternative"]:
                self.assertAlmostEqual(float(r["p_direct_actual_ban"]), float(r["p_direct_alternative"]))
                total += float(r["alternative_A_lines"])
            else:
                self.assertGreater(float(r["p_direct_actual_ban"]), float(r["p_direct_lighter"]))
        self.assertAlmostEqual(total, 5.206533438666364)
