"""Regression checks against a supplied W581 and the standalone clock adapter."""

import copy
import gzip
import json
import os
import unittest
from pathlib import Path

from autobound.campaign.expedition import fixed_clock
from autobound.policy import policy_replay as lua
from autobound.studies import sprint, tempo
from autobound.workspace import PROJECT, source_file

LIBRARY = Path(os.getenv("AUTOBOUND_LUA", lua.LIBRARY))


class ClockChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = next(
            (PROJECT / "output/stage1-27477013").glob("tactics-*/raw/results.jsonl.gz")
        )
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            data = next(
                x["data"] for x in map(json.loads, stream) if x["name"] == "spread"
            )
        # Substitute only instrumentation fields missing from this earlier trial.
        q = dict(data["stages"][0], seed=217, randomCalls=1234)
        start = dict(
            roster=[x["final"] for x in data["units"]],
            seed=217,
            **{k: data[k] for k in ("map", "gear", "supply", "held")},
        )
        cls.base = {
            "speed": {
                "selected": 1,
                "selection": "unchanged",
                "steps": 1,
                "inner": 0,
                "multiplier": 1,
            },
            "start": start,
            "mode": "get",
            "rate": 1,
            "reads": 0,
            "privateReads": 0,
            "battle": q,
            "ticks": q["t"],
            "points": [{"tick": 1, "clock": 0.95 / 60, "memoryKB": 1234}],
            "wall": 30,
        }

    def test_schedule(self):
        files = {
            "study": "tempo",
            "spec": "get:1,get:1,get:3,step:7.5,profile:1",
            "wave": 581,
            "battle_limit": 30000,
        }
        self.assertEqual(tempo.schedule(files)[3], ("step", 7.5))
        self.assertEqual(
            tempo.schedule(dict(files, spec="get:1,get:1,get:1,jit:1"))[-1], ("jit", 1)
        )
        for spec in (
            "get:1,get:1,jit:1",
            "get:1",
            "step:1,get:1",
            "get:1,get:1,profile:3",
            "get:1,get:1,get:101",
            "get:1,get:1,step:nan",
            "get:1,get:1,step:1e2",
            "get:1,get:1,step:00",
            "get:1,get:1,native:8",
        ):
            with self.assertRaises(ValueError):
                tempo.schedule(dict(files, spec=spec))
        with self.assertRaises(ValueError):
            tempo.schedule(dict(files, study="expedition"))

    def test_inputs_and_observations(self):
        r = copy.deepcopy(self.base)
        tempo.validate(r, ("get", 1), 581, 32000)
        r["wall"] /= 2
        r["points"][0]["memoryKB"] *= 2
        result = tempo.describe(2, r, self.base)
        self.assertTrue(result["identical_observations"])
        self.assertEqual(result["same_result_wall_gain"], 2)
        self.assertAlmostEqual(result["effective_dt"], 0.95 / 60)
        r["battle"]["randomCalls"] += 1
        self.assertFalse(tempo.events_match(r, self.base))
        self.assertTrue(tempo.describe(2, r, self.base)["same_result"])
        r["start"]["roster"][0]["traits"] = []
        self.assertIsNone(tempo.describe(2, r, self.base)["same_result_wall_gain"])
        r["start"]["roster"][1]["imprints"][0]["level"] -= 1
        with self.assertRaisesRegex(ValueError, "fixture"):
            tempo.validate(r, ("get", 1), 581, 32000)

    def test_compiler_state_is_reversible(self):
        r = copy.deepcopy(self.base)
        r.update(mode="jit", compiler={"before": False, "during": True, "after": False})
        tempo.validate(r, ("jit", 1), 581, 32000)
        with self.assertRaisesRegex(ValueError, "Invalid speed"):
            tempo.parse_speed("jit:3")
        r["compiler"]["after"] = True
        with self.assertRaisesRegex(ValueError, "Compiler state"):
            tempo.validate(r, ("jit", 1), 581, 32000)

    def test_sprint_excluded_and_wins_have_a_clock_invariant(self):
        files = {
            "study": "sprint",
            "spec": "hammer:947:1000",
            "clock": "get:8",
            "Sprint/clock.lua": "present",
        }
        self.assertEqual(sprint.settings(files)[1], ("get", 8))
        for change in (
            {"spec": "hammer:947:1001"},
            {"spec": "seek:1:2,seek:3:3"},
            {"study": "expedition"},
            {"clock": "profile:1"},
        ):
            with self.assertRaises(ValueError):
                sprint.settings({**files, **change})
        r = {
            "timing": {},
            "event": {"duration": 9.5, "victory": True},
            "ticks": 600,
            "wave": 1,
        }
        fixed_clock(r)
        with self.assertRaisesRegex(ValueError, "clock drift"):
            fixed_clock({**r, "ticks": 200})
        r["event"]["victory"] = False
        fixed_clock({**r, "ticks": 200})
        with self.assertRaisesRegex(ValueError, "Exploratory clock"):
            fixed_clock({**r, "timing": {"probe": {}}})

    def test_foes_and_lost_battles_are_distinct(self):
        r = copy.deepcopy(self.base)
        r["battle"]["foes"][0]["maxhp"] *= 2
        self.assertFalse(tempo.describe(2, r, self.base)["same_foes"])
        r = copy.deepcopy(self.base)
        r["battle"]["result"]["victory"] = False
        self.assertIsNone(tempo.describe(2, r, self.base)["same_result_wall_gain"])
        r["battle"].pop("result")
        self.assertIsNone(tempo.describe(2, r, self.base)["victory"])
        with self.assertRaisesRegex(ValueError, "timing"):
            tempo.validate(r, ("get", 1), 581, 20)


@unittest.skipUnless(LIBRARY.is_file(), "Set AUTOBOUND_LUA to the matching lua51.dll")
class ClockRuntime(unittest.TestCase):
    def test_native_selector_counts_nested_updates_without_cycling(self):
        with lua.Lua(LIBRARY) as vm:
            vm.execute(
                """
            local Tempo={}
            local api={}
            local Z={battle_speed=api}
            local function sortedKeys(t)
               local keys={}
               for k in pairs(t)do keys[#keys+1]=k end
               table.sort(keys)
               return keys
            end
            function api.cycle() error("Preference write")end
            function api.restore() error("Reader")end
            function api.level(b)return b._battleSpeed or 1 end
            function api.multiplier(b)return api.level(b)end
            function api.steps(b,dt)return api.level(b),dt end
            """
                + source_file("Tempo/05_native.lua").read_text(encoding="utf-8")
                + """
            local trial={mode="native",rate=3}
            local b={mode="battle"}
            function b:update(dt)
               if self._speedSubStep then
                  assert(api.multiplier(self)==3)
                  return
               end
               local n,sub=api.steps(self,dt)
               self._speedSubStep=true
               for i=1,n do self:update(sub)end
               self._speedSubStep=nil
            end
            local restore=Tempo.observeSpeed(function(obj,k,v)obj[k]=v end,b,trial)
            b:update(1/60)
            local s=trial.speed
            assert(s.previous==1 and s.selected==3 and s.outer==1 and s.inner==3)
            assert(s.steps==1 and s.multiplier==3 and s.firstSteps[2]==1/60)
            restore()
            assert(not b._battleSpeed and api.level(b)==1)
            """
            )

    def test_only_rescale_battle_and_restore_both_getters(self):
        src = source_file("Lab/61_damage_order.lua").read_text(encoding="utf-8")
        guard = src[
            src.index("local function substituted") : src.index(
                "local function argLabel"
            )
        ]
        clock = source_file("Tempo/00_rates.lua").read_text(encoding="utf-8")
        with lua.Lua(LIBRARY) as vm:
            vm.execute(
                guard
                + """
            local love={timer={getTime=os.clock}}
            local Tempo={}
            local function drawCountNow()return 0 end
            local function initial()return 1 end
            local up={getBattleSpeedMultiplier=initial}
            local function module()return up end
            """
                + clock
                + """
            local seen={}
            local function tick(dt)seen[#seen+1]=dt end
            local s={tick=tick,b={allies={},enemies={}},up={getBattleSpeedMultiplier=initial}}
            local function restored()
               assert(s.tick==tick and up.getBattleSpeedMultiplier==initial and s.up.getBattleSpeedMultiplier==initial)
            end
            local function fight()
               s.b.mode="spin";s.tick(1/60)
               s.b.mode="battle";s.tick(1/60)
               return {t=1,m=up.getBattleSpeedMultiplier(),private=s.up.getBattleSpeedMultiplier()}
            end
            local a=Tempo.timed(s,"step",8,fight)
            assert(seen[1]==1/60 and seen[2]==8/60 and a.ticks==1 and a.battle.m==1 and a.battle.private==1)
            restored()
            local b=Tempo.timed(s,"get",3,fight)
            assert(seen[3]==1/60 and seen[4]==1/60 and b.battle.m==3 and b.battle.private==3)
            assert(b.reads==1 and b.privateReads==1)
            restored()
            assert(not pcall(Tempo.timed,s,"get",2,function() error("cancelled")end))
            restored()
            local before=jit.status()
            for _,enabled in ipairs({false,true})do
               if enabled then jit.on()else jit.off()end
               local c=Tempo.timed(s,"jit",1,fight)
               assert(c.compiler.before==enabled and c.compiler.during and c.compiler.after==enabled)
               assert(jit.status()==enabled and c.battle.m==1 and c.battle.private==1)
               restored()
               local ok,msg=pcall(Tempo.timed,s,"jit",1,function()
                  assert(jit.status());error("cancelled")
               end)
               assert(not ok and msg:find("cancelled") and jit.status()==enabled)
               restored()
            end
            if before then jit.on()else jit.off()end
            """
            )


if __name__ == "__main__":
    unittest.main()
