"""Independent enumeration and algebraic checks for three-card deals and redraws."""
from itertools import permutations
from unittest import TestCase

from autobound.mechanics.economy import assembled, offers


class OfferTests(TestCase):
    def setUp(self):
        self.pool = {str(i):r for i,r in enumerate("CCCCUUURRRLL")}
        self.pool["u"] = "U"
        self.cores = {k:dict(rarity=t) for k,t in self.pool.items()}
        self.echo = {k:dict(offer=False) for k in self.pool}

    def test_grouped_draw_matches_every_order(self):
        wanted, boost = {"1","2","4","7"}, {"1","2"}
        exact = [0.]*4
        for path in permutations(self.pool,3):
            left = dict(self.pool)
            p, locked = 1.,False
            for key in path:
                tier = left[key]
                if locked and tier=="L":
                    p = 0
                    break
                eligible = {k for k in left if left[k]==tier}
                within = (.30 if key in boost else 0)+(1-.30*len(eligible&boost))/len(eligible)
                weight = dict(zip("CURL", offers.band(8,locked=locked)))
                p *= within*weight[tier]/1000
                locked |= tier=="L"
                del left[key]
            exact[len(wanted.intersection(path))] += p
        actual = offers.distribution(self.pool,wanted,offers.band(8),boosted=boost)
        for observed,target in zip(actual,exact):
            self.assertAlmostEqual(observed,target)

    def test_two_possible_first_picks(self):
        a, b = "1","4"
        def miss(wanted, held=()):
            return offers.core_odds(self.cores,self.echo,wanted,len(held)+1,held=held)[0]
        pa, pb, peither = (1-miss(w) for w in ([a],[b],[a,b]))
        both = pa+pb-peither
        after_a, after_b = 1-miss([b],[a]), 1-miss([a],[b])
        brute = (pa-both)*after_a+(pb-both)*after_b+both*max(after_a,after_b)
        r = assembled.completion(self.cores,self.echo,[a,b],retries=2)
        self.assertAlmostEqual(brute,r[0])
        self.assertTrue(r[0]<r[1]<r[2])
        for i, value in enumerate(assembled.completion(self.cores,self.echo,[a],retries=3)):
            self.assertAlmostEqual(value,1-(1-pa)**(i+1))

    def test_favorite_residual_and_legend_cap(self):
        result = offers.distribution(self.pool,["10"],offers.band(8),boosted=["10"])
        self.assertAlmostEqual(result[1],(1-.93**3)*(.30+.70/2))
        self.assertEqual(result[2:],(0.,0.))
        self.assertEqual(offers.band(1),(800,180,20,0))
        self.assertEqual(offers.wait(1, True),4)
        self.assertEqual(sum(map(offers.wait,range(1,9))),110)
        with self.assertRaises(ValueError):
            offers.distribution(self.pool,[],offers.band(1),boosted=["1","2","3"])

    def test_shop_exhaustion(self):
        self.assertEqual(offers.shop_odds(self.cores,["0"],1,list(self.pool)),(1.,0.,0.,0.))
        capped = [k for k,v in self.pool.items() if v != "L"]
        self.assertEqual(offers.shop_odds(self.cores,["10","11"],1,capped),(0.,0.,1.,0.))

    def test_distinct_free_rules(self):
        self.assertEqual([x["charge"] for x in offers.reroll_plan(False,10,2,attempts=5)],[0,0,3,4,0])
        self.assertEqual([x["charge"] for x in offers.reroll_plan(True,10,1,attempts=5)],[0,1,2,3,4])
        self.assertFalse(offers.reroll_step(False,2,3,0)["success"])
        self.assertAlmostEqual(offers.describe([.75,.25,0.,0.],3)["at_least_one_in_repeated_offers"],1-.75**3)
