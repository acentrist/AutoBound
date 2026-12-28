"""Assemble the real watch chunk and run it against a tiny deterministic frame fixture."""
import re
import unittest

from autobound.core.luajit import LuaState, lua_value
from autobound.watch import assemble
from autobound.workspace import source_file
from tests.watch import fixture
from tests.watch.fixture import DLL
from tests.watch.validation import receipts


class WatchBoundary(unittest.TestCase):
    def test_all_live_modules_are_assembled_once(self):
        program, _, parts = assemble.compose()
        self.assertEqual(tuple(parts), assemble.SOURCES)
        assembled = re.findall(r"^-- (\S+/\S+\.lua)$", program, re.M)
        self.assertEqual(tuple(assembled), assemble.SOURCES)
        for group in ("Watch", "Menus", "Intake", "Formation"):
            with self.subTest(group=group):
                files = sorted(source_file(group).glob("*.lua"))
                expected = [f"{group}/{path.name}" for path in files]
                actual = [name for name in assembled if name.startswith(group + "/")]
                self.assertEqual(actual, expected)

    def test_only_reviewed_game_calls(self):
        program, cfg, files = assemble.compose()
        self.assertEqual(cfg["waves"], 0)
        self.assertEqual(cfg["speed"], 1)
        self.assertNotIn("fast", cfg)
        self.assertNotIn("absorption", cfg)
        self.assertNotIn("controls", cfg)
        self.assertNotIn("bulk", cfg)
        for key in ("Controller.padHeld", "imprint_absorbAll", "bulk_intake", "_absorbHold", "Expedition.hold"):
            self.assertNotIn(key, program)
        self.assertFalse(cfg["resume"])
        self.assertNotIn("Expedition/24_hammer.lua", files)
        self.assertTrue(all(not k.startswith(("Practice/", "Lab/", "Clock/", "Sprint/")) for k in files))
        for pattern in (r"\blove\.(mousepressed|mousemoved|keypressed|mousereleased)\b",
                        r"love\.timer\.(?!getTime)", r"math\.random", r"\bdebug\.", r"hitTest",
                        r"\b(?:gameOver|baseHP|_waveResolvedVictory|_waveTimeAcc|_waveEnemyBreached)\s*=[^=]",
                        r"\b(?:b|battlefield)\.wave\.id\s*=[^=]", r"battleFastForward(?:Level)?\s*=[^=]",
                        r"(?i)fastforward(?:button)?rect", r'W\.(?:click|issue)\("speed"',
                        r"love\.event\.push", r"\b(?:endBattle|onWaveEnd|beginBattle)\s*\(", r"(?m)^\s*(?:coins|jungsu)\s*=[^=]", r"love\.mouse\.", r"setPosition\("):
            self.assertIsNone(re.search(pattern, program), pattern)
        self.assertEqual(program.count("Controller.runAction("), 1)
        reviewed = {"love.update": "Watch/80_clock.lua",
                    "getBattleSpeedMultiplier": "Watch/80_clock.lua",
                    "_imprintModalResolve": "Watch/50_roster.lua",
                    "__slotRequest": "Watch/60_turn.lua",
                    ":nudgeColumn(": "Watch/42_nudge.lua",
                    "stone.useCard(": "Watch/35_preparation.lua"}
        for token, expected in reviewed.items():
            self.assertEqual([name for name in files if token in source_file(name).read_text(encoding="utf8")],
                             [expected], token)
        self.assertEqual(program.count("__slotRequestManualBattleStart(true)"), 1)
        self.assertEqual(set(re.findall(r"\b(?:b|slot):([a-zA-Z]+)\(", program)), {
            "requestHammerFateStop", "canHammerFateStop", "nudgeColumn", "setRosterHeld", "beginRosterLift",
            "clampToRosterArea", "dropRoster", "isNudging", "rosterSpriteHit", "areRosterSpritesTouching",
        })
        self.assertEqual(program.count("u.x,u.y=x,y"), 1)

    def test_speed_setting(self):
        self.assertEqual(assemble.compose(), assemble.compose(speed=1))
        for value in (None, 1, 2, 20, 100, 200, 1000, 1001, 10000):
            options = assemble.compose(speed=value)[1]
            self.assertEqual(options["speed"], value)
            self.assertNotIn("fast", options)
        for value in (-1, 0, False, True, 2.5, "50"):
            with self.assertRaisesRegex(ValueError, "speed"):
                assemble.compose(speed=value)

    def test_invalid_horizon(self):
        for n in (-1, 10000, 3.5, True):
            with self.assertRaisesRegex(ValueError, "horizon"):
                assemble.compose(n)


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Scene(unittest.TestCase):
    def session(self, initial=3, change=True, inputs="", *, waves=2):
        with LuaState(DLL) as vm:
            settings = f"initialSpeed={lua_value(initial)};changeManually={lua_value(change)}"
            self.options = fixture.start(vm, waves=waves, setup=settings + "\n" + inputs)
            vm.execute("testFrames()")
            trace = vm.read_json("readTrace", None)
        self.events, self.result = trace["events"], trace["result"]
        self.assertNotEqual(self.result["reason"], "blocked", (self.result, self.events[-4:]))
        self.waves = []
        return receipts.verify(self.events, self.result, self.options, self.waves)

    def test_full_flow_and_second_wave(self):
        report = self.session()
        self.assertEqual(report["reason"], "horizon")
        self.assertEqual(report["waves"], 2)
        self.assertEqual((report["observed_wins"], report["observed_losses"], report["without_result"]), (1, 0, 1))
        self.assertEqual(report["native_speeds"], [1, 2, 3])
        self.assertEqual([r["native_speeds"] for r in self.waves], ["3x > 2x > 1x > 2x", "2x"])
        self.assertEqual([r["result"] for r in self.waves], ["win", "unknown"])
        self.assertEqual([r["purchases"] for r in self.waves], [0, 1])
        self.assertTrue(all(r["spins"] == r["paid"] == 1 for r in self.waves))
        actions = report["transactions"]
        self.assertEqual(actions["shop_buy"], 1)
        self.assertEqual(actions["spin"], 2)
        self.assertNotIn("speed", actions)
        self.assertEqual(actions["hire_pick"], 1)
        screens = [e["data"]["receipt"]["screen"] for e in self.events
                   if e["kind"] == "accepted" and e["data"]["name"].startswith("menu_")]
        self.assertEqual(screens, ["endless", "stage", "difficulty", "nudge", "field"])

    def test_overwrite_is_confirmed_between_difficulty_and_machine_selection(self):
        report = self.session(waves=1, inputs="function mainmenu.getRunSave(stage)return stage==1 end")
        self.assertEqual(report["transactions"]["menu_overwrite"], 1)
        screens = [e["data"]["receipt"]["screen"] for e in self.events
                   if e["kind"] == "accepted" and e["data"]["name"].startswith("menu_")]
        self.assertEqual(screens, ["endless", "stage", "difficulty", "overwrite", "nudge", "field"])

    def test_game_over_ends_an_uncapped_run_once_without_restart(self):
        report = self.session(change=False, waves=0, inputs="""
            local entered
            function injectTestInput(tick)
               local b=battlefield
               if not b or b.mode~="battle" or b.wave.id~=2 then return end
               entered=entered or tick
               if tick-entered==15 then
                  b.baseHP=0;b.gameOver=true
                  b._waveResolvedVictory=false
               end
            end
        """)
        self.assertEqual((report["reason"], report["waves"], report["minimum_hp"]), ("defeat", 2, 0))
        self.assertEqual((report["observed_wins"], report["observed_losses"]), (1, 1))
        self.assertEqual(report["transactions"]["menu_endless"], 1)
        self.assertEqual([e["kind"] for e in self.events[-2:]], ["closed", "end"])
        self.assertTrue(self.events[-2]["data"]["terminal"])

    def test_focus_hover_and_accidental_clicks_leave_the_same_trace(self):
        self.session()
        baseline = self.events[1:-1]
        self.session(inputs="""
        local g,h=love.graphics,love.handlers
        local focused,hovered=true,0
        h.mousefocus=function(f)focused=f end
        h.mousemoved=function()hovered=hovered+1 end
        local function render()end
        g.draw=render
        love.draw=function()
           assert(g.draw==render)
           if focused then g.draw()end
        end
        function injectTestInput(n)
           h.mousefocus(n%4~=0)
           h.mousemoved(50,60,1,0,false)
           assert(hovered==n)
           h.mousepressed(500,60,1,false,1)
           h.mousereleased(500,60,1,false,1)
        end
        """)
        self.assertEqual(self.events[1:-1], baseline)
        self.assertEqual(self.result["muted"]["input"], self.events[-1]["frame"])

    def test_speed_is_always_left_to_the_player(self):
        for initial in (1, 2, 3, None):
            with self.subTest(initial=initial):
                report = self.session(initial, False)
                self.assertEqual(report["reason"], "horizon")
                self.assertEqual(report["native_speeds"], [initial] if initial else [])
                self.assertEqual([r["native_speeds"] for r in self.waves],
                                 [f"{initial}x" if initial else "unknown"]*2)
                self.assertNotIn("speed", report["transactions"])

    def test_manual_input_cannot_play_the_game_or_change_a_pending_action(self):
        result = self.session(change=False, inputs="""
        love.handlers.wheelmoved=love.handlers.mousepressed
        love.handlers.gamepadpressed=love.handlers.mousepressed
        love.handlers.touchpressed=love.handlers.mousepressed
        love.handlers.mousemoved=function(x,y)
           hoverCount=(hoverCount or 0)+1
        end
        Controller.keyAction=function()return "spin"end
        function injectTestInput(n)
           local h=love.handlers
           h.mousemoved(360,60)
           h.mousepressed(500,60,1,false,1)
           h.mousemoved(400,60)
           assert(hoverCount==2*n)
           h.mousereleased(400,60,1,false,1)
           h.mousepressed(100,60,2,false,1)
           h.mousereleased(100,60,2,false,1)
           h.keypressed("space","space",false)
           h.keyreleased("space","space")
           h.touchpressed(1,400,60)
           h.wheelmoved(0,1)
           h.gamepadpressed({},"a")
        end
        """)
        self.assertEqual(result["reason"], "horizon")
        self.assertEqual(result["transactions"]["spin"], 2)
        self.assertEqual(result["transactions"]["shop_buy"], 1)
        self.assertEqual(result["native_speeds"], [3])
        self.assertGreater(self.result["muted"]["input"], 1000)

    def test_short_f8_press_hands_control_back_before_a_purchase(self):
        result = self.session(inputs="""
        local paused
        function injectTestInput(n)
           if paused then
              assert(TestWatch.manual and not TestWatch.pending)
              if n==paused+5 then phase="menu" end
           elseif battlefield and battlefield.wave.id==1 and ui._shopMode then
              paused=n
              love.handlers.keypressed("f8","f8",false)
              love.handlers.keyreleased("f8","f8")
           end
        end
        """)
        self.assertEqual(result["reason"], "operator")
        self.assertEqual(result["waves"], 1)
        self.assertNotIn("shop_buy", result["transactions"])
        handoff = next(event for event in self.events if event["kind"] == "manual")
        self.assertEqual(handoff["data"]["name"], "shop_open")
        handoff["data"]["name"] = "shop_buy"
        with self.assertRaisesRegex(ValueError, "manual handoff"):
            receipts.verify(self.events, self.result, self.options)

    def test_intermediate_screen_is_not_a_receipt(self):
        self.session()
        for name, transient in [("menu_endless", "title"), ("menu_difficulty", "stage")]:
            event = next(e for e in self.events if e["kind"] == "accepted" and e["data"]["name"] == name)
            receipt = event["data"]["receipt"]
            destination = receipt["screen"]
            receipt["screen"] = transient
            with self.assertRaisesRegex(ValueError, "title destination"):
                receipts.verify(self.events, self.result, self.options)
            receipt["screen"] = destination

    def test_progress_does_not_certify_an_unfinished_wave(self):
        self.session()
        start = next(e["n"] for e in self.events if e["kind"] == "request" and e["data"]["name"] == "shop_buy")
        for count, wait in [(start, "activate"), (start+1, "receipt")]:
            result = receipts.verify(self.events[:count], None, self.options, progress=True)
            self.assertEqual((result["reason"], result["waves"], result["pending"], result["next_step"]),
                             ("unsealed", 1, "shop_buy", wait))
            with self.assertRaisesRegex(ValueError, "final receipt"):
                receipts.verify(self.events[:count], self.result, self.options)
        final_without_envelope = receipts.verify(self.events, None, self.options, progress=True)
        self.assertEqual(final_without_envelope["reason"], "unsealed")
        self.events[start]["data"]["control"]["id"] = "shop_sell3"
        with self.assertRaisesRegex(ValueError, "Delivery differs"):
            receipts.verify(self.events[:start+1], None, self.options, progress=True)

    def test_time_starts_at_entry_and_only_charges_completed_battles(self):
        summary = self.session()
        entry = next(e["t"] for e in self.events if e["kind"] == "start")
        first, second = (e for e in self.events if e["kind"] == "closed")
        combat = sum(e["data"]["elapsed"] for e in (first, second))
        elapsed = second["t"] - entry
        self.assertEqual(summary["timing"], dict(opening_s=round(entry, 3), closed_s=round(elapsed, 3),
                                               preparation_s=round(elapsed-combat, 3), combat_s=round(combat, 3)))
        for row, start, end in zip(self.waves, (entry, first["t"]), (first, second)):
            self.assertEqual(row["total_seconds"], round(end["t"]-start, 3))
            self.assertAlmostEqual(row["seconds"]+row["preparation_seconds"], row["total_seconds"], delta=.0011)
        live = receipts.verify(self.events[:second["n"]-1], None, self.options, progress=True)
        self.assertEqual((live["waves"], live["battle"], live["current_speed"], live["target"]), (1, 2, 2, 2))
        self.assertEqual(live["timing"]["closed_s"], self.waves[0]["total_seconds"])
        self.assertEqual(live["timing"]["combat_s"], self.waves[0]["seconds"])
        for bad in (-1, True, elapsed+1):
            first["data"]["elapsed"] = bad
            with self.assertRaisesRegex(ValueError, "duration"):
                receipts.verify(self.events, self.result, self.options)

    def test_audit_rejects_a_speed_request_and_impossible_observation(self):
        self.session()
        event = next(e for e in self.events if e["kind"] == "speed")
        event["data"]["native"] = 4
        with self.assertRaisesRegex(ValueError, "speed observation"):
            receipts.verify(self.events, self.result, self.options)
        prev = next(e for e in reversed(self.events[:event["n"]-1]) if e["kind"] == "accepted")
        event.update(kind="request", data=dict(name="speed", action=prev["data"]["action"]+1))
        with self.assertRaisesRegex(ValueError, "speed input"):
            receipts.verify(self.events, self.result, self.options)
