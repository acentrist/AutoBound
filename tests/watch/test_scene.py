"""Assemble the real watch chunk and run it against a tiny deterministic frame fixture."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from autobound.core.records import digest, load, read_lines, write
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, checkpoints, receipts
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


class WatchBoundary(unittest.TestCase):
    def test_all_watch_modules_are_assembled_once_in_order(self):
        modules = tuple("Watch/" + path.name for path in sorted(source_file("Watch").glob("*.lua")))
        self.assertEqual((*assemble.PLATFORM, *assemble.CONTROLS), modules)
        program, _, _ = assemble.compose()
        self.assertEqual(tuple(re.findall(r"^-- (Watch/\S+\.lua)$", program, re.M)), modules)

    def test_only_screen_scoped_controller_calls(self):
        program, cfg, files = assemble.compose()
        self.assertEqual(cfg["waves"], 0)
        self.assertEqual(cfg["absorption"], "individual")
        self.assertNotIn("bulk", cfg)
        for key in ("Controller.padHeld", "imprint_absorbAll", "bulk_intake", "_absorbHold", "Expedition.hold"):
            self.assertNotIn(key, program)
        self.assertFalse(cfg["trace"])
        self.assertFalse(cfg["inspect"])
        self.assertNotIn("Expedition/24_hammer.lua", files)
        self.assertTrue(all(not k.startswith(("Practice/", "Lab/", "Clock/", "Sprint/")) for k in files))
        for pattern in (r"\blove\.(mousepressed|update|mousemoved|keypressed|mousereleased)\b",
                        r"love\.timer\.(?!getTime)", r"math\.random", r"\bdebug\.", r"hitTest",
                        r"__slotRequest", r"battleFastForward(?:Level)?\s*=[^=]",
                        r"(?i)fastforward(?:button)?rect", r'W\.(?:click|issue)\("speed"',
                        r"love\.event\.push", r"_imprintModalResolve", r"(?m)^\s*(?:coins|jungsu)\s*=[^=]", r"love\.mouse\.", r"setPosition\("):
            self.assertIsNone(re.search(pattern, program), pattern)
        self.assertEqual(program.count("Controller.runAction("), 1)
        self.assertEqual(set(re.findall(r"\b(?:b|slot):([a-zA-Z]+)\(", program)), {
            "requestHammerFateStop", "canHammerFateStop", "setRosterHeld", "beginRosterLift",
            "clampToRosterArea", "dropRoster", "isNudging", "rosterSpriteHit", "areRosterSpritesTouching",
        })
        self.assertEqual(program.count("u.x,u.y=x,y"), 1)

    def test_invalid_horizon(self):
        for n in (-1, 10000, 3.5, True):
            with self.assertRaisesRegex(ValueError, "horizon"):
                assemble.compose(n)


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Scene(unittest.TestCase):
    def session(self, inspect, initial=3, change=True, inputs="", *, pointer=True, waves=2, resume=None, error=None):
        program, options, _ = assemble.compose(waves, inspect=inspect, pointer=pointer, continuation=resume)
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = Path(__file__).with_name("scene.lua").read_text(encoding="utf8")
        with Lua(DLL) as v:
            v.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            v.execute(source)
            if inputs:
                v.execute(inputs)
            v.execute("initialSpeed=" + str(initial or "nil") + ";changeManually=" + lua_value(change))
            v.execute(program)
            v.execute("testFrames()")
        events = list(read_lines(root / "watch.jsonl"))
        result = load(root / "result.json")
        self.root = root
        if error:
            self.assertEqual(result["reason"], "blocked")
            self.assertIn(error, result["detail"])
        else:
            self.assertNotEqual(result["reason"], "blocked", (result, events[-4:]))
        self.waves = []
        self.events, self.result, self.options = events, result, options
        return receipts.verify(events, result, options, self.waves)

    def test_full_flow_and_second_wave(self):
        report = self.session(False)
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

    def test_game_over_ends_an_uncapped_run_once_without_restart_or_new_save(self):
        report = self.session(False, change=False, waves=0, inputs="""
            local entered
            function injectTestInput(tick)
               local b=battlefield
               if not b or b.mode~="battle" or b.wave.id~=2 then return end
               entered=entered or tick
               if tick-entered==15 then
                  b.baseHP=0;b.gameOver=true
                  package.loaded["src.game.achievements"].onWaveEnd(b,
                     {waveId=2,victory=false,duration=1,allyDeaths=1})
               end
            end
        """)
        self.assertEqual((report["reason"], report["waves"], report["minimum_hp"]), ("defeat", 2, 0))
        self.assertEqual((report["observed_wins"], report["observed_losses"]), (1, 1))
        self.assertEqual(report["transactions"]["menu_endless"], 1)
        self.assertEqual([e["kind"] for e in self.events[-2:]], ["closed", "end"])
        self.assertTrue(self.events[-2]["data"]["terminal"])
        self.assertEqual(report["checkpoint"]["after"], 1)
        self.assertFalse((self.root / "checkpoint-2.json").exists())
        for full in (report, receipts.verify(self.events[:-1], None, self.options, progress=True)):
            with self.assertRaisesRegex(ValueError, "defeated run"):
                checkpoints.continuation(self.root, full, assemble.BUILD, 0)

    def test_pointer_does_not_change_a_frame_or_action(self):
        def journal(pointer):
            self.session(False, pointer=pointer, inputs="""
                cursorImage={}
                local function noop()end
                for _,name in ipairs({"push","pop","origin","setScissor","translate","scale",
                                       "setColor","setLineWidth","circle"})do love.graphics[name]=noop end
                love.graphics.draw=function()end
                love.draw=function()love.graphics.draw(cursorImage,1,2)end
            """)
            return self.events[1:-1]
        with_pointer = journal(True)
        stats = self.result["pointer"]
        self.assertEqual(stats["errors"], 0)
        self.assertGreater(stats["native"], 0)
        self.assertEqual(stats["targets"], self.result["accepted"])
        self.assertEqual(journal(False), with_pointer)
        self.assertNotIn("pointer", self.result)

    def test_only_a_completed_wave_can_supply_a_checkpoint(self):
        self.session(False)
        self.assertEqual([e["data"]["after"] for e in self.events if e["kind"] == "checkpoint"], [1, 2])
        self.events = [e for e in self.events if e["kind"] != "checkpoint"]
        index = next(e["n"] for e in self.events if e["kind"] == "closed")
        ref = dict(after=1, hp=7, bytes=150, sha256="1" * 64)

        def insert(i, receipt=ref, duplicate=False):
            event = dict(self.events[i-1], kind="checkpoint", data=receipt)
            history = self.events[:i] + [event] * (2 if duplicate else 1) + self.events[i:]
            return [dict(row, n=n) for n, row in enumerate(history, 1)]

        good = insert(index)
        self.assertEqual(receipts.verify(good, self.result, self.options)["checkpoint"], ref)
        open_run = receipts.verify(good[:-1], None, self.options, progress=True)
        self.assertEqual(open_run["checkpoint"], ref)
        after_action = next(i for i, e in enumerate(self.events, 1) if i > index and e["kind"] == "accepted")
        for bad in [insert(index-1), insert(index, dict(ref, after=2)), insert(index, dict(ref, hp=5)),
                    insert(index, dict(ref, sha256="invalid")), insert(index, duplicate=True), insert(after_action)]:
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                receipts.verify(bad, self.result, self.options)

    def test_resume_segment_does_not_claim_earlier_waves(self):
        first = self.session(False, waves=1)
        source = dict(data=load(self.root / "checkpoint-1.json"), ref=first["checkpoint"])
        report = self.session(False, resume=source, change=False)
        events, result, options = self.events, self.result, self.options
        start = next(e["n"] - 1 for e in events if e["kind"] == "start")
        self.assertEqual([row["wave"] for row in self.waves], [2])
        self.assertEqual(report["transactions"]["menu_resume"], 1)
        self.assertNotIn("menu_nudge", report["transactions"])
        self.assertEqual(report["checkpoint"]["after"], 2)
        self.assertEqual((report["resumed_after"], report["completed_here"], report["waves"]), (1, 1, 2))
        self.assertEqual((report["observed_wins"], report["without_result"]), (0, 1))
        for change in [dict(resume={}), dict(hp=3), dict(wave=0), dict(empty=True), dict(owned=[7])]:
            changed = deepcopy(events)
            changed[start]["data"].update(change)
            with self.subTest(change), self.assertRaises(ValueError):
                receipts.verify(changed, result, options)

    def test_changed_restored_field_stops_before_play(self):
        first = self.session(False, waves=1)
        source = dict(data=load(self.root / "checkpoint-1.json"), ref=first["checkpoint"])
        for mutation, why in (("coins=coins+1", "gold"), ("battlefield.rosterUnits[1].absorbLV=3", "field"),
                              ("battlefield.wave.id=9", "Different field"), ("slot.grid[1][1]='A'", "grid")):
            with self.subTest(mutation):
                report = self.session(False, resume=source, inputs=f"function changeRestored() {mutation} end", error=why)
                self.assertEqual(list(report["transactions"]), ["menu_title", "menu_endless", "menu_stage", "menu_resume"])
                self.assertEqual(report["waves"], 0)

    def test_interrupted_log_restores_the_committed_slot_only(self):
        self.session(False, inputs="""
        function injectTestInput()
           if battlefield and battlefield.wave.id==1 and ui._shopMode then
              love.handlers.keypressed("f8","f8",false)
           end
        end
        """)
        runs = self.root / "runs"
        folder = runs / "watch-interrupted"
        mods = folder / "mods"
        code = mods / assemble.MOD
        code.mkdir(parents=True)
        for name in ("watch.lua", "lovely.toml"):
            (code / name).write_text("-- session test\n")
        write(folder / "manifest.json", dict(schema=1, mode="watch", options=self.options, game={"test": "fixture"},
                                             program=digest(code / "watch.lua"), patch=digest(code / "lovely.toml")))
        slot = mods / "checkpoint-1.json"
        shutil.copyfile(self.root / slot.name, slot)
        # The game-free LÖVE test fixture uses a dummy digest. Populate
        # the fixture journal with the digest of the actual bytes here.
        events = self.events[:-1]
        ref = next(e["data"] for e in events if e["kind"] == "checkpoint")
        ref["sha256"] = hashlib.sha256(slot.read_bytes()).hexdigest()
        raw = b"".join(json.dumps(e).encode() + b"\n" for e in events)
        log = mods / "watch.jsonl"
        log.write_bytes(raw + b'{"data":{"name":"\xe2\x82')
        (mods / "checkpoint-2.json.tmp").write_bytes(b"{")
        (mods / "checkpoint-2.json").write_bytes(b"{}")
        self.assertEqual(checkpoints.latest(runs), folder)
        report = receipts.audit(folder, progress=True)
        self.assertEqual(report["reason"], "unsealed")
        self.assertEqual(report["checkpoint"], ref)
        source = checkpoints.continuation(folder, report, assemble.BUILD, 2)
        self.assertEqual(self.session(False, resume=source, change=False)["completed_here"], 1)
        with self.assertRaises(FileNotFoundError):
            receipts.audit(folder)
        log.write_bytes(raw + b'{"data":{"name":"\xe2\x82"}}\n')
        with self.assertRaises(UnicodeDecodeError):
            receipts.audit(folder, progress=True)

    def test_resume_refuses_an_unrelated_save_before_leaving_the_stage(self):
        first = self.session(False, waves=1)
        source = dict(data=load(self.root / "checkpoint-1.json"), ref=first["checkpoint"])
        report = self.session(False, resume=source, inputs="mainmenu.getRunSave=function()return {}end",
                              error="Wrong Endless save")
        self.assertNotIn("menu_resume", report["transactions"])
        self.assertNotIn("menu_nudge", report["transactions"])
        self.assertEqual(report["waves"], 0)

    def test_failed_boot_recording_stops_before_any_input(self):
        program, _, _ = assemble.compose(2)
        fixture = Path(__file__).with_name("scene.lua").read_text(encoding="utf8")
        for name in ("watch.jsonl", "progress.txt"):
            with self.subTest(name):
                root = Path(self.enterContext(tempfile.TemporaryDirectory()))
                (root / name).mkdir()
                with Lua(DLL) as vm:
                    vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
                    vm.execute(fixture)
                    vm.execute('Controller.clickAt=function()error("Unexpected title action")end')
                    vm.execute(program)
                    vm.execute('testFrames();assert(quit and phase=="menu"and not battlefield)')
                self.assertFalse((root / "result.json").exists())
                self.assertIn(name, load(root / "interrupted.json")["detail"])

    def test_recording_failures_stop_without_resending_game_input(self):
        program, options, _ = assemble.compose(2)
        fixture = Path(__file__).with_name("scene.lua").read_text(encoding="utf8")
        for failure in ("delivery", "flush", "checkpoint", "result", "all"):
            with self.subTest(failure):
                root = Path(self.enterContext(tempfile.TemporaryDirectory()))
                with Lua(DLL) as vm:
                    vm.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
                    vm.execute(fixture)
                    vm.execute("initialSpeed=3;failure=" + lua_value(failure))
                    vm.execute("""
                    local open=io.open
                    io.open=function(path,mode)
                       if (failure=="result"and path:match("/result.tmp$"))or
                          (failure=="all"and spinCount==2 and mode=="wb")then return nil,"disk full"end
                       local f,why=open(path,mode)
                       if not f or not path:match("/watch.jsonl$") then return f,why end
                       return {
                          write=function(_,s,...)
                             if spinCount==2 and (failure=="delivery"or failure=="all")then
                                return nil,"disk full"
                             end
                             if spinCount==2 and failure=="checkpoint"and s:find('"kind":"checkpoint"',1,true)then
                                return nil,"disk full"
                             end
                             return f:write(s,...)
                          end,
                          flush=function()
                             if spinCount==2 and failure=="flush"then return nil,"disk full"end
                             return f:flush()
                          end,
                          close=function()return f:close()end
                       }
                    end
                    """)
                    vm.execute(program)
                    vm.execute("testFrames();assert(quit and spinCount==2)")
                self.assertFalse((root / "result.json").exists())
                message = root / "interrupted.json"
                if failure == "all":
                    self.assertFalse(message.exists())
                else:
                    self.assertIn("disk full", load(message)["detail"])
                events = list(read_lines(root / "watch.jsonl"))
                report = receipts.verify(events, None, options, progress=True)
                self.assertEqual(report["reason"], "unsealed")
                wave = 2 if failure == "result" else 1
                self.assertEqual(report["checkpoint"]["after"], wave)
                self.assertTrue((root / f"checkpoint-{wave}.json").is_file())
                if failure == "checkpoint":
                    # The file was renamed but the journal never committed it.
                    self.assertEqual(report["waves"], 2)
                    self.assertTrue((root / "checkpoint-2.json").is_file())
                    self.assertFalse(report["pending"])
                elif failure != "result":
                    self.assertEqual(report["pending"], "spin")
                    self.assertEqual(report["next_step"], "receipt" if failure == "flush" else "activate")

    def test_failed_slot_replacement_keeps_the_last_confirmed_wave(self):
        for failure, why in (("temporary", "cannot create slot"), ("rename", "Cannot commit private slot")):
            with self.subTest(failure):
                report = self.session(False, error=why, inputs="failure=" + lua_value(failure) + """
                local open,rename=io.open,os.rename
                io.open=function(path,...)
                   if failure=="temporary"and path:match("/checkpoint%-2%.json%.tmp$")then
                      return nil,"cannot create slot"
                   end
                   return open(path,...)
                end
                os.rename=function(src,dst)
                   if failure=="rename"and dst:match("/checkpoint%-2%.json$")then return nil end
                   return rename(src,dst)
                end
                """)
                self.assertEqual((report["waves"], report["checkpoint"]["after"]), (2, 1))
                self.assertFalse((self.root / "checkpoint-2.json").exists())
                self.assertEqual((self.root / "checkpoint-2.json.tmp").exists(), failure == "rename")
                source = dict(data=load(self.root / "checkpoint-1.json"), ref=report["checkpoint"])
                retry = self.session(False, resume=source, change=False)
                self.assertEqual((retry["resumed_after"], retry["completed_here"]), (1, 1))

    def test_focus_hover_and_accidental_clicks_leave_the_same_journal(self):
        self.session(False)
        baseline = self.events[1:-1]
        self.session(False, inputs="""
        local g,h=love.graphics,love.handlers
        local function noop()end
        for _,key in ipairs({"push","pop","origin","setScissor","setColor","setLineWidth","circle","scale"})do
           g[key]=noop
        end
        cursorImage={}
        local focused,draws,hovered,placed=true,0,0,false
        local regain
        h.mousefocus=function(f)focused=f end
        h.mousemoved=function()hovered=hovered+1 end
        g.translate=function()placed=true end
        g.draw=function(image)
           assert(rawequal(image,cursorImage))
           draws=draws+1
           assert(draws==1,"Two cursor draws in one frame")
        end
        love.draw=function()if focused then g.draw(cursorImage,50,60)end end
        function injectTestInput(n)
           if n>1 and focused then assert(draws==1)end
           if not regain and not focused and placed then regain=n end
           if battlefield then assert(regain and hovered==2)end
           if regain and n==regain+1 then assert(placed and hovered==1)end
           if regain and n==regain+2 then assert(not placed and hovered==2)end
           draws=0;placed=false
           h.mousefocus(n%4~=0)
           if regain and n==regain then h.mousemoved(50,60,0,0,false)end
           if regain and n==regain+1 then h.mousemoved(53,60,3,0,false)end
           h.mousepressed(500,60,1,false,1)
           h.mousereleased(500,60,1,false,1)
        end
        """)
        self.assertEqual(self.events[1:-1], baseline)
        stats = self.result["pointer"]
        self.assertGreater(stats["native"], 0)
        self.assertGreater(stats["sprite"], 0)
        self.assertEqual(stats["errors"], 0)
        self.assertEqual(self.result["muted"]["input"], self.events[-1]["frame"])

    def test_speed_is_always_left_to_the_player(self):
        for initial in (1, 2, 3, None):
            with self.subTest(initial=initial):
                report = self.session(False, initial, False)
                self.assertEqual(report["reason"], "horizon")
                self.assertEqual(report["native_speeds"], [initial] if initial else [])
                self.assertEqual([r["native_speeds"] for r in self.waves],
                                 [f"{initial}x" if initial else "unknown"]*2)
                self.assertNotIn("speed", report["transactions"])

    def test_manual_input_cannot_play_the_game_or_change_a_pending_action(self):
        result = self.session(False, change=False, inputs="""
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

    def test_short_f8_press_is_captured_between_draws(self):
        result = self.session(False, inputs="""
        function injectTestInput(n)
           if n==500 then
              love.handlers.keypressed("f8","f8",false)
              love.handlers.keyreleased("f8","f8")
           end
        end
        """)
        self.assertEqual(result["reason"], "operator")
        self.assertEqual(result["frames"], 500)

    def test_stop_during_next_purchase_keeps_the_previous_boundary(self):
        result = self.session(False, inputs="""
        function injectTestInput()
           if battlefield and battlefield.wave.id==1 and ui._shopMode then
              love.handlers.keypressed("f8","f8",false)
           end
        end
        """)
        self.assertEqual(result["reason"], "operator")
        self.assertEqual(result["checkpoint"]["after"], 1)
        self.assertNotIn("shop_buy", result["transactions"])
        source = dict(data=load(self.root / "checkpoint-1.json"), ref=result["checkpoint"])
        report = self.session(False, resume=source, change=False)
        self.assertEqual(report["completed_here"], 1)
        self.assertEqual(report["transactions"]["shop_buy"], 1)

    def test_intermediate_screen_is_not_a_receipt(self):
        self.session(False)
        for name, transient in [("menu_endless", "title"), ("menu_difficulty", "stage")]:
            event = next(e for e in self.events if e["kind"] == "accepted" and e["data"]["name"] == name)
            receipt = event["data"]["receipt"]
            destination = receipt["screen"]
            receipt["screen"] = transient
            with self.assertRaisesRegex(ValueError, "title destination"):
                receipts.verify(self.events, self.result, self.options)
            receipt["screen"] = destination

    def test_progress_does_not_certify_an_unfinished_wave(self):
        self.session(False)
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
        summary = self.session(False)
        entry = next(e["t"] for e in self.events if e["kind"] == "start")
        first, second = (e for e in self.events if e["kind"] == "closed")
        combat = sum(e["data"]["elapsed"] for e in (first, second))
        elapsed = second["t"] - entry
        self.assertEqual(summary["timing"], dict(opening_s=round(entry, 3), closed_s=round(elapsed, 3),
                                               preparation_s=round(elapsed-combat, 3), combat_s=round(combat, 3)))
        self.assertEqual([r["game_seconds"] for r in self.waves], [3, ""])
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
        self.session(False)
        event = next(e for e in self.events if e["kind"] == "speed")
        event["data"]["native"] = 4
        with self.assertRaisesRegex(ValueError, "speed observation"):
            receipts.verify(self.events, self.result, self.options)
        prev = next(e for e in reversed(self.events[:event["n"]-1]) if e["kind"] == "accepted")
        event.update(kind="request", data=dict(name="speed", action=prev["data"]["action"]+1))
        with self.assertRaisesRegex(ValueError, "speed input"):
            receipts.verify(self.events, self.result, self.options)

    def test_inspection_only(self):
        r = self.session(True)
        self.assertEqual(r["reason"], "inspected")
        self.assertEqual(r["actions"], 0)
        self.assertFalse(self.waves)
