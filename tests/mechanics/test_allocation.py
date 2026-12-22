"""Small exact comparisons for shared donor assignment and Stage 1 placement."""
import unittest
from collections import Counter
from random import Random

from autobound.mechanics.combat import formations
from autobound.mechanics.journey import road
from autobound.mechanics.roster import allocation, growth


def records(tags):
    return [(i, dict(tag=tag, before=dict(id=11), victim=dict(grade="normal", id=100+i)))
            for i, tag in enumerate(tags, 1)]


class Assignment(unittest.TestCase):
    def test_two_prisms(self):
        order = "A"*10+"B"*10+"C"*10+"D"*10+"E"*7
        plan = allocation.quotas(Counter(order), 2)
        self.assertEqual(sum(sum(x.values()) for x in plan), 47)
        t = allocation.apply("hindsight", [11,12], [1,2],
                             {1:records(order[:30]),2:records(order[30:])}, plan)
        self.assertEqual(t["final"],47)
        self.assertIsNone(t["completed"])
        self.assertEqual(sorted(t["fields"][-1]["individual"]),[22,25])

    def test_fixed_order_and_early_fillers(self):
        random = Random(515)
        for size in (1,2,3,6):
            for _ in range(30):
                order = list("abcdefghijklmn")+random.choices("abcdefghi",k=random.randrange(180))
                random.shuffle(order)
                totals = Counter(order)
                plan = allocation.quotas(totals,size)
                stat = allocation.apply("hindsight", list(range(11,11+size)), [9], {9:records(order)},plan)
                self.assertEqual(stat["final"],growth.shared_ceiling(totals,size))
                self.assertEqual(stat["credit"]+stat["converted"],len(order))
                self.assertEqual(stat["final"],stat["credit"]-stat["displaced"])
                self.assertEqual(len({t["donor"] for t in stat["trace"]}), len(stat["trace"]))
                self.assertEqual(sum((Counter(a) for a in plan), Counter()) <= totals, True)

    def test_enumerate_small_pools(self):
        # Compare the best attainable single result with every possible
        # replacement, including keeping the old five slots and converting.
        states = {()}
        tags = "abcdeffagffcbg"
        for index, tag in enumerate(tags):
            options = set()
            for item in states:
                s = dict(item)
                for key in ([None,*s] if len(s) == 5 and tag not in s else [None]):
                    changed, _, _ = allocation.change(s,tag,key)
                    options.add(tuple(sorted(changed.items())))
            states = options
            expected = max(sum(dict(k).values()) for k in states)
            self.assertEqual(expected, growth.ceiling(Counter(tags[:index+1])))

    def test_drop_and_cap(self):
        slots = dict(a=1,b=1,c=2,d=4,e=5)
        self.assertEqual(allocation.change(slots,"e"),(slots,0,True))
        self.assertEqual(allocation.change(slots,"f"),(slots,0,True))
        self.assertEqual(allocation.change(slots,"f","d"),(dict(a=1,b=1,c=2,f=1,e=5),4,False))
        with self.assertRaises(ValueError):
            allocation.change(slots,"e","a")
        with self.assertRaises(ValueError):
            allocation.change({},"x","a")
        self.assertEqual(allocation.choose("frequency",[slots,dict(e=3)],"e",Counter("aaaa")), (1,None))
        self.assertEqual(allocation.choose("frequency",[slots],"f",Counter("abcddefbbfff")), (0,"a"))
        self.assertEqual(allocation.choose("keep",[slots],"f",Counter("ff")), (0,None))
        self.assertEqual(allocation.choose("normal",[slots],"volley",Counter()), (0,"a"))

    def test_empty_window(self):
        untreated = allocation.experiment(dict(rows=[]),[11],[])
        self.assertIsNone(untreated["start"])
        for result in untreated["outcomes"].values():
            self.assertEqual(result["fields"],[])
            self.assertIsNone(result["completed"])

    def test_origin_and_roles(self):
        self.assertEqual(set(road.PANELS["original"]) & set(road.PANELS["fresh"]), set())
        self.assertEqual(len(set(road.POLICIES)),len(road.POLICIES))
        self.assertEqual(len(set(road.SEEDS)),len(road.SEEDS))
        for variant, source in road.TRAINING.items():
            suffix = variant.removeprefix("frequency") if variant.startswith("frequency") else variant[-1]
            self.assertEqual(source, {"W": "mixed", "A": "archer", "Candle": "tornCandle", "Seed": "tornSeed"}[suffix])
            self.assertIn(variant,road.POLICIES)

    def test_layout_boundaries(self):
        self.assertEqual(formations.clamp((0,300)),[234,244])
        self.assertEqual(formations.clamp((600,0)),[394,174])
        for layout in ("line","protect"):
            positions = [formations.place(layout,i) for i in range(8)]
            self.assertEqual(len(set(map(tuple, positions))),8)
            for p in positions:
                self.assertEqual(formations.clamp(p),p)
        for name, i in (("bad",0),("line",-1),("protect",8)):
            with self.assertRaises(ValueError):
                formations.place(name,i)


if __name__ == "__main__":
    unittest.main()
