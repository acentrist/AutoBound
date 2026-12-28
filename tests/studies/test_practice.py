"""Practice is a dedicated visible process with a one-action receipt barrier."""

import copy
import os
import unittest
from pathlib import Path

from autobound.core.records import digest
from autobound.policy import policy_replay
from autobound.studies import practice
from autobound.workspace import PROJECT, logical_name, source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", policy_replay.LIBRARY))


class PracticeConfig(unittest.TestCase):
    def test_adaptive_policies_use_only_the_decisions(self):
        import hashlib

        from autobound.core.luajit import lua_value
        from autobound.policy.roster_index import load_book

        digest_book = hashlib.sha256(("Expedition.book=" + lua_value(load_book()) + "\n").encode()).hexdigest()
        for policy in ("vanguard", "vanguardpivot", "endurance"):
            parts = set(practice.decisions(policy))
            self.assertEqual("Pivot/10_route.lua" in parts, policy != "vanguard")
            self.assertEqual("Endurance/10_policy.lua" in parts, policy == "endurance")
            self.assertNotIn("Roster/40_adapter.lua", parts)
            files = {"study": "practice", "waves": 12, "steps": 60,
                     "build": "27477013", "policy": policy, "roster.lua": digest_book}
            for p in [*(source_file(k) for k in parts - {"roster.lua"}), *source_file("Practice").glob("*.lua")]:
                files[logical_name(p)] = digest(p)
            self.assertEqual(practice.config(files), 1)
            for key in ("roster.lua", "Roster/40_adapter.lua", "Lab/98_series.lua"):
                with self.assertRaises(ValueError):
                    practice.config({**files, key: "other"})
        with self.assertRaises(ValueError):
            practice.decisions("unknown")

    def test_no_profile_or_clock_in_the_visible_adapter(self):
        files = {"study": "practice", "waves": 0, "steps": 1, "build": "27477013"}
        for path in [
            *(source_file(k) for k in practice.decisions("pivot")),
            *source_file("Practice").glob("*.lua"),
        ]:
            files[logical_name(path)] = digest(path)
        self.assertEqual(practice.config(files), 1)
        self.assertEqual(practice.config({**files, "waves": 1000, "steps": 120}), 1)
        for update in (
            {"waves": 1001},
            {"steps": 0},
            {"spec": "hammer:947:1000"},
            {"Lab/98_journey.lua": "driver"},
            {"clock": "get:8"},
            {"build": "other"},
            {"Practice/00_session.lua": "tampered"},
        ):
            with self.assertRaises(ValueError):
                practice.config({**files, **update})


class Journal(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.data = {
            "reason": "horizon",
            "entries": 9,
            "frames": 30,
            "updates": 300,
            "actions": 1,
            "waves": 1,
            "profile": {"stage": 1},
            "isolated": True,
        }
        actions = [
            ("inspect", {"phase": "menu", "active": False}),
            ("launch", {"stage": 1}),
            ("start", {"state": {"wave": 0, "count": 0, "mode": "spin"}}),
            ("open", {"wave": 1}),
            ("plan", {"wave": 1}),
            (
                "request",
                {
                    "id": 1,
                    "kind": "battle",
                    "wave": 1,
                    "proposal": {
                        "input": {"units": [{"id": 11}], "used": 1, "limit": 8},
                        "roles": [{"id": 11}],
                    },
                },
            ),
            (
                "accepted",
                {
                    "id": 1,
                    "kind": "battle",
                    "wave": 1,
                    "receipt": {"wave": 1, "actors": 1},
                },
            ),
            (
                "settlement",
                {"waveId": 1, "victory": True, "shield": False, "duration": 7},
            ),
            ("closed", {"wave": 1, "victory": True, "terminal": False}),
        ]
        for i, (kind, data) in enumerate(actions):
            self.events.append({"frame": i, "step": i * 2, "kind": kind, "data": data})

    def test_one_full_cycle(self):
        result = practice.audit(self.data, self.events)
        self.assertEqual(result["completed"], 1)
        self.assertEqual(result["accepted"], {"battle": 1})
        self.assertEqual(result["hp_lost"], 0)

    def test_boss_follower_leaves_before_assigning_actors(self):
        boss = dict(id=8, follower=True, tier="boss", kind="Grimwolf Orc", boss=True, leaves=80)
        veteran = dict(id=11, follower=True, tier="minion", kind="Orc Veteran")
        units = [boss,dict(id=9),veteran]
        p = dict(input=dict(units=units, used=1, limit=8), roles=[dict(id=u["id"]) for u in units])
        r = dict(wave=80, actors=2, entryIds=[9,11])
        practice.receipt("battle", p, r, {}, 80)
        for changes in (dict(entryIds=[8,9,11], actors=3), dict(entryIds=[11,9]),
                        dict(entryIds=[9]), dict(actors=1)):
            with self.subTest(changes), self.assertRaises(ValueError):
                practice.receipt("battle", p, r | changes, {}, 80)
        with self.assertRaises(ValueError):
            practice.receipt("battle", p, r | dict(wave=79), {}, 79)

    def test_every_admission_reconciles_with_settlement(self):
        events = copy.deepcopy(self.events)
        data = dict(self.data, admission=1)
        recv = events[6]["data"]["receipt"]
        with self.assertRaisesRegex(ValueError, "entry roster"):
            practice.audit(data, events)
        recv.update(entryIds=[11])
        unit = dict(id=14, kind="Orc Veteran", follower=True)
        events[8]["data"]["followers"] = [unit]
        self.assertEqual(practice.audit(data, events)["wins"], 1)
        for bad in ([unit,unit], [dict(id=14)], [dict(unit,boss=True,leaves=7,tier="boss")]):
            events[8]["data"]["followers"] = bad
            with self.assertRaises(ValueError):
                practice.audit(data, events)
        events[8]["data"]["followers"] = {}
        self.assertEqual(practice.audit(data, events)["wins"], 1)
        proposal = events[5]["data"]["proposal"]
        proposal["input"]["units"].append(unit)
        proposal["roles"].append({"id":14})
        recv.update(entryIds=[11,14], actors=2)
        with self.assertRaisesRegex(ValueError, "during preparation"):
            practice.audit(data, events)

    def test_pressure_uses_prior_paid_fighters_only(self):
        events = copy.deepcopy(self.events)
        data = dict(self.data, policy="vanguardpivot")
        events[2]["data"]["policy"] = data["policy"]
        p = events[5]["data"]["proposal"]
        v = p["input"]
        v.update(wave=1, pressure=False, gear=[])
        v["units"][0]["rank"] = 1
        v["units"].append({"id": 23, "follower": True})
        p["roles"].append({"id": 23})
        p["items"] = []
        events[6]["data"]["receipt"]["actors"] = 2
        events[4]["data"]["input"] = v
        settled = events[7]["data"]
        settled.update(paid=[{"id": 11, "result": {"alive": False}}], pressure=True)
        self.assertEqual(practice.audit(data, events)["wins"], 1)
        for target, key, replacement in (
            (settled, "pressure", False),
            (v, "pressure", True),
            (settled["paid"][0], "id", 23),
            (v["units"][0], "rank", 2),
            (p, "items", [{"id": "32", "level": 1}]),
        ):
            orig = target[key]
            target[key] = replacement
            with self.assertRaises(ValueError):
                practice.audit(data, events)
            target[key] = orig

    def test_settlement_damage_before_a_same_frame_heal(self):
        events = copy.deepcopy(self.events)
        meta = {**self.data, "entries": 11, "profile": {"stage": 1, "hp": 7}}

        def change(before, after):
            return {
                "frame": 7,
                "step": 14,
                "kind": "hp",
                "data": {"wave": 1, "before": before, "after": after},
            }

        events[7]["data"]["hp"] = 5
        events[8]["data"]["hp"] = 7
        events[7:8] = [change(7, 5), events[7], change(5, 7)]
        self.assertEqual(practice.audit(meta, events)["hp_lost"], 2)
        for i in (7, 9):
            with self.assertRaises(ValueError):
                practice.audit({**meta, "entries": 10}, events[:i] + events[i + 1 :])

    def test_first_real_practice_receipts(self):
        folder = (
            PROJECT / "output/stage1-27477013/experiments/practice-27477013-df39039199fe"
        )
        from autobound.studies import private_study

        info = private_study.replay(folder, practice.analyze, practice.OUTPUTS)
        result = info["verification"]
        self.assertEqual(
            (result["completed"], result["wins"], result["hp_lost"]), (3, 3, 0)
        )
        self.assertEqual((result["unresolved"], result["stale"]), (0, 0))
        self.assertEqual(sum(result["accepted"].values()), 33)
        self.assertEqual(info["record"]["profile"]["machine"], "nudge")
        self.assertFalse(info["eligible_for_clear"])
        if DLL.is_file():
            self.assertEqual(practice.replay_archive(folder, DLL), 3)

    def test_reject_incomplete_or_reordered_work(self):
        for index, field, replacement in [
            (1, "stage", 2),
            (3, "wave", 2),
            (6, "id", 9),
            (6, "kind", "spin"),
            (7, "waveId", 2),
            (8, "victory", False),
            (8, "terminal", True),
        ]:
            events = copy.deepcopy(self.events)
            events[index]["data"][field] = replacement
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                practice.audit(self.data, events)
        for i in (0, 2, 3, 4, 5, 6, 7, 8):
            events = self.events[:i] + self.events[i + 1 :]
            with self.subTest(missing=i), self.assertRaises(ValueError):
                practice.audit({**self.data, "entries": 8}, events)

    def test_pause_with_pending_action(self):
        log = self.events[:6]
        data = {**self.data, "reason": "paused", "entries": len(log)}
        result = practice.audit(data, log)
        self.assertEqual(result["unresolved"], 1)
        self.assertEqual(result["completed"], 0)
        with self.assertRaises(ValueError):
            practice.audit({**data, "reason": "horizon"}, log)

    def test_zero_quote_spends_an_ordinary_slot_without_payment(self):
        p = {"input": dict(credits=0, credit=False, price=0, gold=78,
                           n=4, paid=3, total=7, left=3)}
        r = dict(gold=78, extra=0, credits=0, cost=0, armed={}, index=4, total=8, left=2, paid=3)
        practice.receipt("spin", p, r, {}, 3)
        for field, value in (("paid", 4), ("credits", 1), ("gold", 0), ("left", 3), ("total", 7)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                practice.receipt("spin", p, {**r, field: value}, {}, 3)

    def test_double_charges_and_reel_stops(self):
        p = {
            "input": {
                "credits": 0,
                "credit": False,
                "price": 100,
                "gold": 500,
                "n": 1,
                "total": 0,
                "left": 6,
            }
        }
        stops = {i: {"index": i, "age": i} for i in range(1, 4)}
        r = {
            "gold": 200,
            "extra": 200,
            "credits": 0,
            "cost": 100,
            "armed": {"double": True, "hammer": True},
            "index": 1,
            "total": 1,
            "left": 5,
            "hammer": {
                "stops": [1, 2, 3],
                "strips": ["ABC"] * 3,
                "actual": [{"stop": i, "age": i} for i in range(1, 4)],
            },
        }
        practice.receipt("spin", p, r, stops, 1)
        for field, val in (("gold", 400), ("extra", 0), ("index", 0)):
            with self.assertRaises(ValueError):
                practice.receipt("spin", p, {**r, field: val}, stops, 1)
        with self.assertRaises(ValueError):
            practice.receipt("spin", p, r, {2: stops[2]}, 1)

    def test_only_actual_actor_can_receive(self):
        a, d = {"id": 1, "level": 2}, {"id": 3, "signature": "blind", "level": 1}
        p = {"count": 2, "before": a, "victim": d, "input": {"units": [a, d]}}
        r = {"count": 1, "member": {"id": 1, "level": 4}, "tag": "blind"}
        practice.receipt("intake", p, r, {}, 1)
        for delta in ({"tag": "poison"}, {"member": d}, {"count": 2}, {"member": a}):
            with self.assertRaises(ValueError):
                practice.receipt("intake", p, {**r, **delta}, {}, 1)

    def test_shop_level_and_balance(self):
        p = {
            "cost": 2,
            "action": {"pos": 1, "id": "51"},
            "input": {
                "essence": 5,
                "cards": [{"id": "51", "cost": 2, "available": True, "level": 0}],
            },
        }
        r = {"essence": 3, "id": "51", "level": 1}
        practice.receipt("shop_buy", p, r, {}, 1)
        for field, val in (("essence", 2), ("level", 0), ("id", "52")):
            with self.assertRaises(ValueError):
                practice.receipt("shop_buy", p, {**r, field: val}, {}, 1)


@unittest.skipUnless(DLL.is_file(), "Set AUTOBOUND_LUA to the game LuaJIT library")
class ActionBarrier(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(policy_replay.Lua(DLL))
        self.vm.execute(
            """
        Run={data={actions=0},step=1,wave=1}
        function json(x)return tostring(x)end
        log={}
        function Run.record(k,t)log[#log+1]={k,t}end
        """
            + source_file("Practice/10_receipts.lua").read_text(encoding="utf8")
        )

    def test_expiring_boss_does_not_shift_the_paid_actor(self):
        self.vm.execute("""
        Expedition={vanguard={}}
        function module() return {} end
        """ + source_file("Practice/30_roster.lua").read_text(encoding="utf8") + """
        local boss={isShadowMinion=true,shadowTier="boss",isBossFollower=true,
            kind="Orc",followerLeavesAtWave=80}
        local vet={isShadowMinion=true,shadowTier="minion",kind="Veteran"}
        local paid={}
        Run.b={rosterUnits={boss,vet}}
        local field=Run.followers()
        field[3]={id=3,symbol="A"}
        local archer={rosterIndex=2,sym="A",alive=true}
        local b={rosterUnits={vet,paid},allies={
           {rosterIndex=1,sym="ENEMY_Veteran"},archer,{sym="decoy"}}}
        local entry=Run.admitRoster(b,field,80)
        assert(#entry==2 and entry[1]==2 and entry[2]==3)
        assert(#Run.paid==1 and Run.paid[1].actor==archer and Run.paid[1].id==3)
        assert(not pcall(Run.admitRoster,b,field,79))
        archer.sym="W"
        assert(not pcall(Run.admitRoster,b,field,80))
        archer.sym="A"
        b.rosterUnits={paid,vet}
        assert(not pcall(Run.admitRoster,b,field,80))
        """)

    def test_one_pending_until_confirmed(self):
        self.vm.execute("""
        local n=0
        local function purchase()assert(log[1][1]=="request");n=n+1;return 18 end
        Run.issue("purchase",{},purchase,function(result,age)
           if age==2 then assert(result==18);return "accepted",{balance=result}end
        end)
        assert(Run.poll() and n==1)
        assert(not pcall(Run.issue,"purchase",{},purchase))
        Run.step=3
        assert(not Run.poll() and n==1 and not Run.pending)
        assert(log[2][1]=="accepted" and log[2][2].receipt.balance==18)
        """)

    def test_timeouts_and_errors_freeze_further_spending(self):
        self.vm.execute("""
        local n=0
        local function transfer()n=n+1 end
        Run.issue("transfer",{},transfer,function()end,2)
        Run.step=3
        assert(not pcall(Run.poll) and Run.pending and log[2][1]=="unresolved")
        assert(not pcall(Run.issue,"transfer",{},transfer) and n==1)
        """)

    def test_stale_offer_and_callback_cleanup(self):
        self.vm.execute("""
        local changed=0
        local ok=Run.unchanged(42,function()return 43 end,function()changed=1 end)
        assert(not ok and changed==0)
        local p={name="original"}
        assert(not pcall(Run.bound,{{p,"name","a"},{p,"name","b"},{p,"absent",true}},function()
            assert(p.name=="b" and p.absent)
            error("cancel")
        end))
        assert(p.name=="original" and p.absent==nil)
        assert(not pcall(Run.bound,{{p,"name","changed"},{false,"bad",true}},function()end))
        assert(p.name=="original")
        """)
