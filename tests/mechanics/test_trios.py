"""Bound the interpretation of equal-level Stage 1 trial contrasts."""
import unittest

from autobound.mechanics.combat import formations, trios


def battle(seed, win, *, mob="wolf", chosen="a", hp=None):
    return dict(seed=seed, source=2, hosts=[], final=hp if hp is not None else (1 if win else 0),
                ended=dict(victory=win), allies=[dict(chosen=chosen)],
                events=[dict(id=mob, clock=1, hosts=[], elite=[])])


class Trios(unittest.TestCase):
    def test_cost(self):
        team = trios.design("share221")
        paths = {key: dict(sym="W", grade="prism" if key == "majesty" else "normal")
                 for keys in team["sets"] for key in keys}
        split = formations.cost(team, paths, {})
        focused = formations.cost(trios.design("share500"), paths, {})
        self.assertEqual(split["grades"], {"prism": 5, "normal": 60})
        self.assertEqual(focused["donors"], split["donors"])
        self.assertNotEqual(focused["loadouts"], split["loadouts"])
        self.assertEqual(trios.design("support-0206")["gear"], ["02", "06"])
        for name in ("share510", "anchor-x", "random-02"):
            with self.assertRaises(ValueError):
                trios.design(name)

    def test_groups(self):
        cases = list(trios.schedule())
        self.assertEqual(len(cases), len(dict(cases)))
        self.assertEqual(len(cases), 148)
        self.assertEqual(sum(len(v) for k,v in cases), 888)
        for k, seeds in cases:
            team, wave, level = k.split("/")
            self.assertEqual(level, "100")
            self.assertEqual(len(set(seeds)), len(seeds))
            for metric, key in trios.comparison_keys(team):
                self.assertIn(f"{key}/{wave}/{level}", dict(cases))

    def test_matching(self):
        rows = [battle(1, True), battle(2, False), battle(3, False)]
        control = [battle(2, True, chosen="b"), battle(3, False, mob="other"), battle(1, False)]
        diff = trios.compare(rows, control)
        self.assertEqual([diff[x] for x in ("positive","negative","tied","equal_spawns","equal_choices")],
                         [1,1,1,2,2])
        self.assertEqual([r["seed"] for r in diff["matches"]], [1,2,3])
        self.assertEqual([r["base_delta"] for r in diff["matches"]], [1,-1,0])

    def test_interaction(self):
        cases = {k: [battle(1, k.startswith("anchor")), battle(2, k.startswith(("major", "revive")))]
                 for k,_ in trios.schedule()}
        panel = trios.factorial(cases)["none/150"]
        self.assertEqual([r["difference"] for r in panel["labels"]], [1,-2])
        self.assertEqual(panel["delta"], -1)
        self.assertEqual(panel["equal"], 2)
        cases["major-02/100/100"][0]["seed"] = 10
        with self.assertRaises(ValueError):
            trios.factorial(cases)
