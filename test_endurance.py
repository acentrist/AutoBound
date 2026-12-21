"""Long runs share the same safe choices in the simulator and in practice."""
import os
from pathlib import Path
import unittest

import battle_clock
import expedition as ex
import expedition_preflight as launch
from expedition_store import load
import policy_replay as replay


LIBRARY = Path(os.getenv("AUTOBOUND_LUA", replay.LIBRARY))


def line():
    marks = [dict(id=k, level=1) for k in ("blind", "earthquake")]
    return [
        dict(owner="A09", symbol="A", grade="prism", imprints=[dict(id="overlord", level=3)]),
        *(dict(symbol="A", grade="advanced", imprints=marks) for _ in range(4)),
        *(dict(follower=True) for _ in range(4)),
    ]


class LongRun(unittest.TestCase):
    def test_isolation_and_limits(self):
        frozen = load(ex.HERE / "vanguardpivot.json")
        files = dict(frozen["files"], spec="endurance:6181:1450", study="expedition")
        with self.assertRaises(ValueError):
            launch.validate(files, frozen)
        for filename in (*replay.LONG_POLICY, "Endurance/20_adapter.lua"):
            files[filename] = ex.digest(ex.HERE / filename)
        self.assertEqual(launch.validate(files, frozen), 1)
        self.assertTrue(battle_clock.control(files))
        for spec in ("endurance:1:0", "endurance:1:10000", "endurance:1:1350,hammer:73:50",
                     "vanguardpivot:12:1200", "endurance:1:65,vanguardpivot:2:23"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                launch.validate(dict(files, spec=spec), frozen)


@unittest.skipUnless(LIBRARY.is_file(), "Set AUTOBOUND_LUA to the game LuaJIT library")
class Policy(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(replay.Lua(LIBRARY))
        self.vm.prepare()
        self.vm.pivot()
        self.vm.vanguard()
        self.vm.priorities()
        self.vm.endurance()

    def test_cross_check_hosts_with_duplicates_and_early_reward(self):
        hosts = load(next((ex.HERE / "output").glob("build-27477013-*/hosts.json")))
        self.vm.execute("""
        function check(t)
           assert(Expedition.choices.door(t.cards,t.wave,t.units)==t.pos)
        end
        """)
        for w, units in ((149, line()), (150, line()), (150, line()[:-1])):
            for first in hosts:
                for second in hosts:
                    cards = [dict(body="royal",gear="royal",reward="core"),
                             dict(body=first,gear=second,reward="gold"),
                             dict(body="blood",gear="sand",reward="fate")]
                    pos = ex.endurance_door(w, units, cards, hosts)
                    if w == 149 or len(units) == 8:
                        self.assertEqual(pos, 1)
                    self.vm.call("check", dict(cards=cards, units=units, wave=w, pos=pos))

    def test_protect_slots_and_only_buy_heart_when_ready(self):
        self.vm.execute("""
        function check(t)
           local V=Expedition.vanguard
           local v={cards={{id="48",available=true,cost=10},{id="03",available=true,cost=1}},
                    essence=10,step=3,price=3,hammer=true,order=6}
           local gear={{id="51",level=2},{id="32",level=3},{id="01",level=3},
                       {id="02",level=3},{id="06",level=3},{id="07",level=3},{id="11",level=2}}
           local c=V.context(t.wave,gear,t.pressure)
           local a=V.shop({},v,t.units,c)
           assert(a.kind==t.kind and (a.kind~="buy" or a.id=="48"))
           gear[8]={id="48",level=1}
           v.step=1
           assert(V.shop({},v,t.units,V.context(t.wave,gear)).kind=="leave")
        end
        """)
        # Reuse the actual identity structure of a trained High Elf.
        for w, pressure, count, buy in ((101,False,9,True),(100,False,9,False),
                                         (120,True,9,False),(160,False,8,False)):
            units = line()[:count]
            for i, unit in enumerate(units):
                unit.update(id=i+1, rank=3, level=100, traits=[])
                if unit.get("grade") == "advanced":
                    unit["owner"] = "A03"
            self.vm.call("check", dict(wave=w, pressure=pressure, units=units, kind="buy" if buy else "leave"))
