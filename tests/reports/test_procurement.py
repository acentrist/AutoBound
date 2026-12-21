import unittest

from autobound.reports.procurement import material_stream


class Materials(unittest.TestCase):
    def setUp(self):
        d = dict(id=4,symbol="W",grade="legendary")
        self.one = dict(wave=1,decision=dict(task="earthquake",target="W"),hands=[],
                        stones=[dict(stone="14",quest="A10",joined=[d],used=True)],spins=[],steps=[])
        self.two = dict(wave=2,decision=dict(task="recruits",target="D"),
                        hands=[dict(tries=[dict(cards=["23","26","27"])])],
                        spins=[dict(ok=True,price=150,double=True,mods={},joined=[
                                   dict(id=5,symbol="D",grade="prism")]),dict(ok=False,price=200)],
                        steps=[dict(kind="intake",tag="earthquake",victim=d,
                                    before=dict(id=3,owner="A03",imprints=[]),
                                    after=dict(imprints=[dict(id="earthquake",level=1)]))])

    def test_later_use_and_changed_target(self):
        segments, events = material_stream([self.one,self.two],dict(legendary_W=1,prism_D=1))
        x,y = segments
        self.assertEqual((x["legendary_W"],x["spin_cost"],y["spin_cost"]),(1,0,350))
        self.assertEqual(y["golden_offer"],2)
        item = events[0]
        self.assertEqual([item[k] for k in ("obtained","wave","quest","stone","grade","target","receiver")],
                         [1,2,"A10","14","legendary","D",3])
        self.assertIsNone(item["spin"])

    def test_no_double_count_or_inferred_conversion(self):
        with self.assertRaisesRegex(ValueError,"counted twice"):
            material_stream([self.one,self.one],dict(legendary_W=2))
        self.two["steps"][0]["after"]["imprints"] = []
        phases,events = material_stream([self.one,self.two],dict(legendary_W=1,prism_D=1))
        self.assertEqual(events,[])
        with self.assertRaisesRegex(ValueError,"summary mismatch"):
            material_stream([self.one],dict(prism_W=1))
