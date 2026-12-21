"""Independent accounting checks for prepared W41 direct jackpot calculations."""
import itertools
import math
import unittest
from collections import Counter

from autobound.mechanics.roster import growth
from autobound.mechanics.slots import delivery, jackpot, settlement

WEIGHTS = dict(W=.2, A=.2, S=.2, M=.15, H=.15, D=.1)


def enumerate_credits(tokens):
    """All grade paths in a small problem. Keep Special and both pity counters."""
    credit = {g: [0.,0.,0.] for g in ("normal","advanced","rare","legendary","special")}
    total = third = 0.
    one = joint = 0.

    def walk(i, rare, legendary, probability, current):
        nonlocal total, third, one, joint
        if i == len(tokens):
            total += probability
            if current["prism"] > 2:
                third += probability
            counts = {g:current[g] for g in credit}
            for g,n in counts.items():
                for j,amount in enumerate((min(5,n),min(10,n),n)):
                    credit[g][j] += probability*amount
            one += probability*growth.shared_ceiling(counts,1)
            joint += probability*growth.shared_ceiling(counts,2)
            return
        k = tokens[i]
        outcomes = (("special",1.),) if k == "J" else (("prism",1.),) if k == "P" else (
            settlement.rarity_outcomes(rare,legendary,k in "BG",k in "BD"))
        for grade,chance in outcomes:
            current[grade] += 1
            walk(i+1, *settlement.advance(rare,legendary,grade), probability*chance, current)
            current[grade] -= 1

    walk(0,0,0,1.,Counter())
    return total, third, one, joint, credit


class DirectJackpots(unittest.TestCase):
    def test_joker_conditioning(self):
        for b in (0,1,2):
            for q,j in ((.28,.015),(.30,.035),(.2,0),(.35,.35)):
                observed = Counter()
                for free in itertools.product("WJ",repeat=6-b):
                    k = free.count("J")
                    observed[k+b] += (q-j)**(6-b-k)*j**k
                expected = jackpot.joker_weights(q,j,b)
                self.assertAlmostEqual(sum(expected.values()),1.)
                for k,w in expected.items():
                    self.assertAlmostEqual(observed[k],q**(6-b)*w)
        for q,j,b in ((0,0,2),(.2,.3,1),(1.,0,3)):
            with self.assertRaises(ValueError):
                jackpot.joker_weights(q,j,b)

    def test_supplementary_grants(self):
        for k in range(10):
            boards = list(jackpot.masks(k))
            self.assertEqual(len(set(boards)), math.comb(9,k))
            for code in boards:
                extras = list(jackpot.extra_grants(code,True,True,4))
                expected = delivery.payment(code, multiplier=2, ids=("20","22"))
                self.assertEqual(extras[1:],expected["extras"])
                self.assertEqual(extras[0],("FourLeafClover",expected["calls"][1]["sym"],2))
                kinds = "".join(x for x,_,_ in jackpot.schedule(code,2,None,False,extras,4))
                self.assertEqual(kinds.count("P"),expected["guaranteed"])
                self.assertEqual(len(kinds),16+sum(t[2] for t in extras))
                self.assertLessEqual(len(kinds),27)
                self.assertEqual(kinds.count("J"),2*sum(c["sym"]=="Joker" for c in expected["calls"])+
                                 sum(n for _,s,n in extras if s=="Joker"))

    def test_clover_follows_its_row(self):
        board = "WWWJJJWWW"
        extra = list(jackpot.extra_grants(board,True,True,9))
        with self.assertRaises(ValueError):
            list(jackpot.schedule(board,1,9,True,extra))
        grants = list(jackpot.schedule(board,1,9,True,extra,9))
        self.assertEqual([s for _,s,line in grants if line is None], [1]*6+[2]+[3]*2)
        self.assertEqual([t for t,s,_ in grants if s==3], ["G","N","N"])
        self.assertEqual([t for t,s,_ in grants if s==2], ["J","J"])
        self.assertEqual({r for _,r,_ in jackpot.choices(board,True,True)},{1,4,7})
        self.assertAlmostEqual(sum(p for _,_,p in jackpot.choices(board,True,True)),1)

    def test_counter_paths(self):
        for t in ("JNBGDPP","J"*19+"NBDGPP","J"*20+"NDNNNPP","GPP"+"J"*20+"NN"):
            mass, third, one, joint, grades = enumerate_credits(t)
            self.assertAlmostEqual(mass,1.)
            for g, moments in grades.items():
                for a,b in zip(jackpot.capped(t,g),moments):
                    self.assertAlmostEqual(a,b)
            c = jackpot.moments(t)
            self.assertAlmostEqual(c["one"],one)
            self.assertAlmostEqual(c["joint"],joint)
            self.assertAlmostEqual(c["any_extra_prism"],third)
            ordered = jackpot.moments(jackpot.canonical(t))
            for k in c:
                self.assertAlmostEqual(c[k],ordered[k])
        self.assertEqual(jackpot.canonical("N"*21+"PP"),"N"*21+"PP")
        self.assertAlmostEqual(jackpot.capped("J"*20+"N","rare")[2],.065)
        self.assertAlmostEqual(jackpot.capped("J"*19+"N","rare")[2],.045)

    def test_base_rates_match_standalone_settlement(self):
        for code in ("WWWWWWWWW","WJWWWWWWW","WJJJJJJJJ","JJJJJJJJW","WWJJJWWWW"):
            for cell in (None,code.index("W")+1):
                for grin in (False,True):
                    tokens = "".join(t for t,_,_ in jackpot.schedule(code,2,cell,grin,[]))
                    calc = jackpot.moments(jackpot.canonical(tokens))
                    direct = settlement.forecast(code,cell,2,0,0,grin)
                    self.assertAlmostEqual(calc["prism"],direct["mean"])
                    self.assertAlmostEqual(calc["any_extra_prism"],direct["beyond_guaranteed"])

    def test_example(self):
        x2 = jackpot.calculate(WEIGHTS,["15","07"])
        self.assertAlmostEqual(x2["direct"],.2**6)
        self.assertAlmostEqual(x2["paid"]["prism"],2.014)
        self.assertAlmostEqual(x2["third"],(1-.999**14)*.2**6)
        self.assertLess(x2["paid"]["one"], x2["paid"]["joint"])
        self.assertLess(x2["paid"]["joint"],14.)
        ref = jackpot.calculate(WEIGHTS,jackpot.EXAMPLES["reference"].split())
        self.assertAlmostEqual(ref["match"], .035+.965*.25/(1-.2*.75/.8))
        self.assertAlmostEqual(ref["direct"],ref["match"]**5)
        for name, codes in jackpot.EXAMPLES.items():
            a = jackpot.calculate(WEIGHTS,codes.split())
            b = jackpot.calculate(WEIGHTS,codes.split(),"note")
            self.assertGreaterEqual(b["direct"],a["direct"])
            self.assertAlmostEqual(a["direct"],b["direct"]*(b["match"] if "14" in codes else 1))

    def test_invalid(self):
        for ids in (["07"],["15"],["15","07","07"],["15","07","45"],
                    ["15","07",*jackpot.OPTIONS]):
            with self.assertRaises(ValueError):
                jackpot.calculate(WEIGHTS,ids)
        for phase, target, ban in (("pre","W","A"),("fresh","A","A"),("note","J","S")):
            with self.assertRaises(ValueError):
                jackpot.calculate(WEIGHTS,["07","15"],phase,target,ban)


if __name__ == "__main__":
    unittest.main()
