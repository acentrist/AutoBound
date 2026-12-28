"""Run the Windows player with only PowerShell and Windows on PATH."""
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from autobound.core.luajit import LuaState, lua_value
from autobound.core.records import load
from autobound.watch import assemble, player_inputs
from autobound.workspace import PROJECT
from tests.watch import fixture

CONTROL_MODES = ({}, {"speed": 100}, {"speed": None})


class Inputs(unittest.TestCase):
    def test_player_inputs_match_the_reviewed_checkout(self):
        for path, expected in player_inputs.artifacts().items():
            self.assertEqual(path.read_bytes(), expected, "Refresh with python -m autobound player-inputs --write")


@unittest.skipUnless(fixture.DLL.is_file(), "Needs LuaJIT")
class LiveControls(unittest.TestCase):
    def play(self, setup="", *, resume=False, waves=2, reason="horizon", detail=None, program=None):
        if program is None:
            program, _, _ = assemble.compose(waves=waves, resume=resume)
        for value in ("watch.jsonl", "checkpoint", "privateSlot", "src.save", "src.game.achievements",
                      "src.game.run_report", "love.filesystem", "love.event.quit", "os.rename", "W.file(",
                      "blocked.json", "result.json", "setSlot", "noteDefeat", "absorb_lock", "menu_confirm"):
            self.assertNotIn(value, program)
        with LuaState(fixture.DLL) as vm:
            for name in ("scene.lua", "player.lua"):
                vm.execute(fixture.source(name))
            vm.execute(setup)
            vm.execute(program)
            vm.execute("testFrames()")
            if reason:
                vm.execute(f"checkStop({lua_value(reason)},{lua_value(detail)})")

    def test_game_receives_both_waves_and_manual_speed_changes(self):
        self.play("""
        changeManually=true
        function afterStop(calls,actions)
           assert(calls.wave==2 and calls.hover>0 and actions[40]==1 and actions[80]==1 and not actions[75])
           assert(battlefield.wave.id==2 and battlefield.battleFastForwardLevel==2)
           assert(spinCount==2 and #ui._itemPurchased==1)
        end
        """)

    def test_default_controls_leave_the_game_clock_and_speed_controls_alone(self):
        self.play("""
        local function native()end
        love.update=native
        changeManually=true
        function duringPlay()
           assert(love.update==native)
        end
        function afterStop(calls,actions)
           assert(calls.wave==2 and calls.hover>0 and actions[40]==1)
           assert(spinCount==2 and #ui._itemPurchased==1)
           assert(battlefield.battleFastForwardLevel==2 and hasStatus("prep "))
           for level=1,3 do assert(hasStatus("native "..level.."x"))end
        end
        """)

    def test_accelerated_updates_dispatch_once_and_keep_the_game_loop(self):
        setup = """
        local frames,updates,battles,hires=0,0,0,0
        local clock,work=love.timer.getTime,0
        love.timer.getTime=function()return clock()+work end
        local function update(dt)
           work=work+.0002
           updates=updates+1
           if not battlefield then return end
           local b=battlefield
           if b.classSelect then
              local m=b.classSelect
              m.onMercContractSelect=function(u)
                 assert(u==m.options[1].mercCandidate)
                 hires=hires+1
                 Controller.clickAt(200)
              end
           end
           if b.mode=="battle"then b._waveTimeAcc=(b._waveTimeAcc or 0)+dt end
        end
        love.update=update
        function __slotCanStartBattleNow()
           return battlefield.mode=="spin"and spinsLeft==0 and not slot.spin.active
        end
        function __slotRequestManualBattleStart(pressed)
           assert(pressed and __slotCanStartBattleNow())
           battles=battles+1
           Controller.clickAt(800)
           battlefield._waveTimeAcc=0
        end
        function duringPlay()
           frames=frames+1
           love.update(1/60)
        end
        function afterStop(calls,actions)
           assert(calls.wave==2 and spinCount==2 and battles==2 and hires==1)
           assert(actions[80]==1 and actions[400]==1 and #ui._itemPurchased==1)
           assert(updates>frames*5 and love.update==update and hasStatus("native 3x"))
        end
        """
        for speed in (100, 10000, None):
            with self.subTest(speed=speed):
                program, _, _ = assemble.compose(waves=2, speed=speed)
                self.play(setup, program=program)

    def test_resume_in_all_modes_loads_the_late_save_without_starting_over(self):
        for mode in CONTROL_MODES:
            with self.subTest(mode=mode):
                program, _, _ = assemble.compose(1598, resume=True, **mode)
                self.play("""
                makeNativeSave()
                nativeSave.wave=1598
                function afterStop(calls,actions)
                   assert(actions[75]==1 and not actions[70]and not actions[80])
                   assert(not actions[720]and not nativeClicks)
                   assert(hasStatus("Opening Stage 1 Endless save at W1598"))
                   assert(calls.wave==1 and spinCount==1 and battlefield.wave.id==1598)
                end
                """, program=program)

    def test_resume_stops_if_the_save_changes_on_the_menu(self):
        for mode in CONTROL_MODES:
            program, _, _ = assemble.compose(2, resume=True, **mode)
            for change, detail in [("nativeSave=nil", "No Stage 1"), ("nativeSave.wave=1", "save changed")]:
                with self.subTest(mode=mode, change=change):
                    self.play(f"""
                    makeNativeSave()
                    function duringPlay()if hasStatus('Opening Stage')then {change} end end
                    function afterStop(calls,actions)
                       assert(not battlefield and not actions[70]and not actions[75]and not actions[80])
                       assert(not nativeClicks and not mainmenu.exitConfirm.active)
                    end
                    """, program=program, reason="blocked", detail=detail)

    def test_all_modes_start_at_w1_and_automatically_replace_an_existing_save(self):
        for mode in CONTROL_MODES:
            program, _, _ = assemble.compose(1, **mode)
            for has_save in (False, True):
                with self.subTest(mode=mode, has_save=has_save):
                    self.play("hasSave=" + lua_value(has_save) + """
                    if hasSave then makeNativeSave()end
                    function afterStop(calls,actions)
                       assert(actions[70]==1 and actions[80]==1 and not actions[75])
                       assert(not actions[760]and not nativeClicks)
                       if hasSave then assert(actions[720]==1)
                       else assert(not actions[720])end
                       assert(calls.wave==1 and battlefield.wave.id==1)
                    end
                    """, program=program)

    def test_all_modes_stop_if_resume_has_no_save(self):
        for mode in CONTROL_MODES:
            with self.subTest(mode=mode):
                program, _, _ = assemble.compose(2, resume=True, **mode)
                self.play("""
                function afterStop(calls,actions)
                   assert(not battlefield and not actions[70]and not actions[75]and not actions[80])
                   assert(not nativeClicks and not mainmenu.exitConfirm.active)
                end
                """, program=program, reason="blocked", detail="No Stage 1 Endless save found")

    def test_mid_wave_resume_keeps_spins_and_skips_opening_purchases(self):
        self.play("""
        makeNativeSave()
        function changeRestored()
           spinsInWave=1;paidSpinsInWave=1;spinCount=58
        end
        function afterStop(calls,actions)
           assert(actions[75]==1 and not actions[400]and #ui._itemPurchased==0)
           assert(spinCount==59 and calls.wave==1)
        end
        """, resume=True)

    def test_locked_overflow_allows_manual_correction_and_f9_without_another_spin(self):
        self.play("""
        local waiting,handled
        function duringPlay(n)
           if not battlefield then return end
           local b=battlefield
           if not waiting and spinsInWave==1 and not slot.spin.active then
              waiting=n;manualInput=true
              local u=b.rosterUnits[1]
              u.grade="prism"
              for i=2,9 do
                 b.rosterSymbols[i]="D"
                 b.rosterUnits[i]={sym="D",grade="normal",rank=1,absorbLV=1,absorbLocked=true}
              end
           elseif waiting and n==waiting+20 then
              assert(hasStatus("No safe donor at 9/8")and hasStatus("Manual control"))
              assert(not b.absorbMode and not b.imprintModal and #b.rosterUnits==9)
              for i=2,9 do assert(b.rosterUnits[i].absorbLocked)end
              b.rosterUnits={b.rosterUnits[1]};b.rosterSymbols={"W"}
              tapKey("f9");handled=true
           elseif handled then manualInput=false end
        end
        function afterStop(calls,actions)
           assert(handled and hasStatus("AutoBound resumed")and calls.wave==1 and spinCount==1)
        end
        """, waves=1)

    def test_save_confirmation_starts_below_the_view_in_any_language(self):
        for speed, handler in ((1, True), (10000, True), (None, True), (10000, False)):
            with self.subTest(speed=speed, handler=handler):
                program, _, _ = assemble.compose(1, speed=speed)
                self.play("handler=" + lua_value(handler) + ";useNative=" + lua_value(handler and speed != 1) + """
                makeNativeSave()
                local c=mainmenu.exitConfirm
                local targets,click=Controller.bridge.targets,Controller.clickAt
                local direct,visible=0,0
                function duringPlay(n)
                   if not c.active or n<c.ready then return end
                   c.prompt="保存データを上書きしますか？"
                   -- The actual dialog first exposes Yes 54 units below the viewport.
                   local y=n<c.ready+30 and ui.virtual.H+54 or ui.virtual.H-47
                   c.rectYes={id="yes",x=241,y=y,w=40,h=20}
                end
                Controller.bridge.targets=function(ctx)
                   local list=targets(ctx)
                   if ctx=="confirm"and c.rectYes then list[1]=c.rectYes end
                   return list
                end
                if handler then
                   function mainmenu._confirmPress(x,y)
                      assert(useNative and x==261 and y==ui.virtual.H+64)
                      direct=direct+1
                      click(720)
                   end
                end
                Controller.clickAt=function(x,y,...)
                   if c.active then
                      assert(not useNative and x==261 and y==ui.virtual.H-37)
                      visible=visible+1
                      return click(720)
                   end
                   return click(x,y,...)
                end
                function afterStop(calls,actions)
                   assert(direct+visible==1 and actions[720]==1 and not actions[760])
                   assert(calls.wave==1 and battlefield.wave.id==1)
                end
                """, program=program)

    def test_physical_clicks_cannot_interfere_with_automatic_overwrite(self):
        for on_release in (False, True):
            with self.subTest(on_release=on_release):
                self.play("clickOnRelease=" + lua_value(on_release) + """
                makeNativeSave()
                local tried
                function duringPlay(n)
                   local c=mainmenu.exitConfirm
                   if c.active and n>=c.ready then
                      clickWindow(760)
                      clickWindow(720)
                      tried=true
                   end
                end
                function afterStop(calls,actions)
                   assert(tried and not nativeClicks and not actions[760])
                   assert(actions[70]==1 and actions[720]==1 and actions[80]==1 and not actions[75])
                   assert(calls.wave==1 and spinCount==1)
                end
                """, waves=1)

    def test_other_confirmations_never_accept_a_save_choice(self):
        for change in ("c.action='exit'", "c.newRun=nil", "c.newRun.stage=2",
                       "c.newRun.difficulty=1", "c.newRun.endless=false"):
            with self.subTest(change=change):
                self.play("""
                makeNativeSave()
                function duringPlay()
                   local c=mainmenu.exitConfirm
                   if not c.active then return end
                   """ + change + """
                   clickWindow(720)
                end
                function afterStop(calls,actions)
                   assert(actions[70]==1 and not actions[720]and not nativeClicks and not battlefield)
                end
                """, reason="blocked", detail="Unexpected new run confirmation")

    def test_unanswered_difficulty_without_a_dialog_still_times_out(self):
        self.play("""
        maxFrames=2700
        local click=Controller.clickAt
        Controller.clickAt=function(x,...)if x~=70 then return click(x,...)end end
        function afterStop()
           assert(not mainmenu.exitConfirm.active and not battlefield)
        end
        """, reason="blocked", detail="No receipt for menu_difficulty / diff2")

    def test_unexpected_overwrite_at_startup_is_not_accepted(self):
        self.play("""
        mainmenu.exitConfirm={active=true,action="newrun",newRun={stage=1,difficulty=3,endless=true}}
        function afterStop(calls,actions)
           assert(not next(actions)and not nativeClicks and not battlefield)
        end
        """, reason="blocked", detail="Unexpected save replacement")

    def test_overwrite_stops_if_the_request_changes_before_delivery(self):
        self.play("""
        makeNativeSave()
        function duringPlay(n)
           local c=mainmenu.exitConfirm
           if c.active and n==c.ready+3 then
              c.newRun={stage=1,difficulty=3,endless=true}
           end
        end
        function afterStop(calls,actions)
           assert(actions[70]==1 and not actions[720]and not nativeClicks and not battlefield)
        end
        """, reason="blocked", detail="Save confirmation changed")

    def test_missing_overwrite_receipt_does_not_repeat_yes(self):
        self.play("""
        makeNativeSave()
        maxFrames=2700
        local click=Controller.clickAt
        local attempts=0
        Controller.clickAt=function(x,...)
           if x==720 then attempts=attempts+1;return end
           return click(x,...)
        end
        function afterStop(calls,actions)
           assert(attempts==1 and actions[70]==1 and not actions[80]and not battlefield)
        end
        """, reason="blocked", detail="No receipt for menu_overwrite / yes")

    def test_saved_final_forms_need_no_promotion_history(self):
        program, _, _ = assemble.compose(resume=True)
        with LuaState(fixture.DLL) as vm:
            vm.execute(fixture.source("scene.lua"))
            vm.execute(program.removesuffix("return true\n") + """
            local count=0
            local book=Expedition.book
            for name,expected in pairs(Watch.finalClasses)do
               local form=book.forms[book.owners[expected]]
               local unit={rank=3,grade=form.grade,sym=form.symbol,absorbLV=form.minimum,subclassKey=name}
               assert(Watch.member(unit).owner==expected)
               unit.awakening={unitId=expected}
               unit.subclassKey=nil
               assert(Watch.member(unit).owner==expected)
               unit.subclassKey=name;unit.awakening.unitId="other"
               assert(not pcall(Watch.member,unit))
               count=count+1
            end
            assert(count==62)
            """)

    def test_closed_console_does_not_leave_manual_input_blocked(self):
        program, _, _ = assemble.compose()
        program = program.removesuffix("return true\n") + 'Watch.pipe="fixture"'
        self.play("""
        io.open=function()return nil,"closed"end
        function afterStop(calls,actions)assert(not battlefield and not next(actions))end
        """, program=program, reason=None)

    def test_lost_console_before_a_click_cancels_the_pending_input(self):
        program, _, _ = assemble.compose()
        program = program.removesuffix("return true\n") + 'Watch.pipe="fixture"'
        self.play("""
        local closed=false
        local pipe={flush=function()return true end,close=function()closed=true end}
        function pipe:write(line)
           if mainmenu.stageSelect and mainmenu.stageSelect.diffActive then return nil,"closed"end
           return true
        end
        io.open=function()return pipe end
        function afterStop(calls,actions)
           assert(closed and actions[60]==1 and not actions[70]and not battlefield)
        end
        """, program=program, reason=None)

    def test_lost_console_at_save_prompt_leaves_the_decision_to_the_player(self):
        program, _, _ = assemble.compose()
        program = program.removesuffix("return true\n") + 'Watch.pipe="fixture"'
        self.play("""
        makeNativeSave()
        local saved=nativeSave
        local lost,frame
        local pipe={flush=function()return true end,close=function()end}
        function pipe:write(line)
           if lost then return nil,"closed"end
           if line:find("Replacing the existing Stage 1 save",1,true)then
              assert(line:find("[progress] ",1,true)==1)
              lost=frame
           end
           return true
        end
        io.open=function()return pipe end
        function duringPlay(n)frame=n end
        function afterStop(calls,actions)
           assert(lost and frame-lost<=17 and not actions[720])
           assert(mainmenu.exitConfirm.active and not nativeClicks and nativeSave==saved and not battlefield)
           clickWindow(760)
           assert(nativeClicks[760]==1 and not mainmenu.exitConfirm.active and nativeSave==saved)
        end
        """, program=program, reason=None)

    def test_invalid_save_never_opens_a_fresh_run(self):
        for change, detail in [
            ("nativeSave=nil", "No Stage 1"), ("nativeSave.stage=2", "Nudge"),
            ("nativeSave.state.machine='blast'", "Nudge"), ("nativeSave.difficulty=1", "Nudge"),
            ("nativeSave.wave=3", "past the requested"), ("nativeSave.state.battlefield.baseHP=0", "Incomplete"),
            ("mainmenu.exitConfirm={active=true,action='newrun',newRun={stage=1,difficulty=3,endless=true}}", "new run confirmation"),
        ]:
            with self.subTest(change):
                self.play("makeNativeSave();" + change + """
                function afterStop(calls,actions)
                   assert(not battlefield and not actions[70]and not actions[75]and not actions[80])
                   assert(not actions[720]and not nativeClicks)
                end
                """, resume=True, reason="blocked", detail=detail)

    def test_resume_checks_the_field_before_spending(self):
        for change in ("coins=0", "battlefield.wave.id=3", "battlefield.endless.seed=2",
                       "battlefield.rosterUnits[1].absorbLV=7", "battlefield.baseHP=2"):
            with self.subTest(change):
                self.play(f"makeNativeSave();function changeRestored(){change} end" + """
                function afterStop(calls,actions)
                   assert(actions[75]==1 and not actions[80]and spinCount==0 and #ui._itemPurchased==0)
                end
                """, resume=True, reason="blocked", detail="restored field")

    def test_f8_manual_purchase_then_f9_resumes_without_another_charge(self):
        self.play("""
        local paused,resumed
        maxFrames=3600
        function duringPlay(n)
           if not paused and battlefield and battlefield.wave.id==1 and ui._shopMode then
              paused=n;manualInput=true;tapKey("f8")
           elseif paused and n==paused+3 then
              assert(hasStatus("Manual control")and #ui._itemPurchased==0)
              tapKey("f8")
              clickWindow(400)
           elseif paused and n==paused+1900 then
              assert(#ui._itemPurchased==1 and jungsu==12 and spinCount==1 and ui._shopMode)
              tapKey("f9");resumed=true
           elseif resumed then manualInput=false end
        end
        function afterStop(calls,actions)
           assert(resumed and hasStatus("AutoBound resumed")and calls.wave==2 and spinCount==2)
           assert(not actions[400]and nativeClicks[400]==1 and #ui._itemPurchased==1)
        end
        """)

    def test_f9_rechecks_an_unanswered_overwrite_after_manual_control(self):
        self.play("""
        makeNativeSave()
        local paused
        function duringPlay(n)
           if not paused and mainmenu.exitConfirm.active then
              paused=n;manualInput=true;tapKey("f8")
           elseif paused and n==paused+40 then
              assert(hasStatus("Manual control")and mainmenu.exitConfirm.active)
              tapKey("f9")
           elseif paused and n>paused+40 then manualInput=false end
        end
        function afterStop(calls,actions)
           assert(paused and not nativeClicks and actions[720]==1 and actions[70]==1)
           assert(hasStatus("AutoBound resumed")and calls.wave==1)
        end
        """, waves=1)

    def test_manual_yes_then_f9_rejoins_at_machine_selection(self):
        self.play("""
        makeNativeSave()
        local paused
        function duringPlay(n)
           if not paused and mainmenu.exitConfirm.active and n>mainmenu.exitConfirm.ready then
              paused=n;manualInput=true;tapKey("f8")
           elseif paused and n==paused+2 then clickWindow(720)
           elseif paused and n==paused+3 then tapKey("f9")
           elseif paused and n>paused+3 then manualInput=false end
        end
        function afterStop(calls,actions)
           assert(paused and nativeClicks[720]==1 and not actions[720]and actions[70]==1 and actions[80]==1)
           assert(hasStatus("AutoBound resumed")and calls.wave==1)
        end
        """, waves=1)

    def test_f9_waits_for_a_spin_to_settle_and_never_repeats_it(self):
        self.play("""
        local paused
        function duringPlay(n)
           if not paused and slot and slot.spin.active then paused=n;manualInput=true;tapKey("f8")
           elseif paused and n==paused+1 then tapKey("f9")
           elseif paused and n==paused+18 then
              assert(hasStatus("Press F9 to retry")and spinCount==1 and not slot.spin.active)
              tapKey("f9")
           elseif paused and n>paused+18 then manualInput=false end
        end
        function afterStop(calls,actions)
           assert(paused and spinCount==1 and calls.wave==1 and hasStatus("AutoBound resumed"))
        end
        """, waves=1)

    def test_f9_can_return_during_battle_or_the_next_preparation(self):
        for delay in (5, 70):
            with self.subTest(delay=delay):
                self.play("delay=" + str(delay) + """
                local paused
                function duringPlay(n)
                   if not paused and battlefield and battlefield.mode=="battle"then
                      paused=n;manualInput=true;tapKey("f8")
                   elseif paused and n==paused+delay then tapKey("f9")
                   elseif paused and n>paused+delay then manualInput=false end
                end
                function afterStop(calls,actions)
                   assert(paused and hasStatus("AutoBound resumed")and calls.wave==2)
                   assert(spinCount==2 and actions[400]==1 and actions[40]==1)
                end
                """)

    def test_manual_defeat_ends_automation_and_never_restarts(self):
        self.play("""
        local paused
        function duringPlay(n)
           if not paused and battlefield and battlefield.mode=="battle"then
              paused=n;manualInput=true;tapKey("f8")
           elseif paused and n==paused+5 then
              battlefield.baseHP=0;battlefield.gameOver=true;tapKey("f9")
           end
        end
        function afterStop(calls,actions)
           assert(paused and actions[40]==1 and not hasStatus("AutoBound resumed"))
        end
        """, reason="defeat")

    def test_defeat_stops_once_and_leaves_result_screen_open(self):
        self.play("""
        local entered
        function duringPlay(n)
           local b=battlefield
           if b and b.mode=="battle"and b.wave.id==2 then
              entered=entered or n
              if n-entered==15 then b.baseHP=0;b.gameOver=true end
           end
        end
        function afterStop(calls,actions)
           assert(battlefield.gameOver and actions[40]==1 and spinCount==2)
        end
        """, waves=0, reason="defeat")


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh") and fixture.DLL.is_file(),
                     "Needs Windows, pwsh and LuaJIT")
class Player(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory(prefix="AutoBound (player) ")))
        self.spec = load(PROJECT / "runtime/inputs.json")

    def start_shell(self, command):
        shell = Path(shutil.which("pwsh"))
        system = Path(os.environ["SystemRoot"])
        path = os.pathsep.join(map(str, (shell.parent, system / "System32", system)))
        env = dict(os.environ, PATH=path, AUTOBOUND_ROOT=str(PROJECT))
        prelude = r"""
$ErrorActionPreference = 'Stop'
if (Get-Command python,python3,py,uv,dotnet -ErrorAction SilentlyContinue) { throw 'Unexpected dependency' }
$watch = Join-Path $env:AUTOBOUND_ROOT 'scripts\Watch.ps1'
"""
        return subprocess.Popen([str(shell), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", prelude + command],
                                cwd=self.work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf8",
                                errors="replace", env=env)

    def shell(self, command):
        with self.start_shell(command) as child:
            message, _ = child.communicate(timeout=60)
            self.assertEqual(child.returncode, 0, message)
            return message

    def play_in_fixture(self, resume=False, close_tab=False, setup="", speed=None):
        library = self.work / "steamapps"
        game = library / "common/Slotbound"
        game.mkdir(parents=True)
        for name in self.spec["game"]:
            shutil.copyfile(assemble.DEFAULT_GAME / name, game / name)
        app = self.spec["app"]
        shutil.copyfile(assemble.DEFAULT_GAME.parents[1] / f"appmanifest_{app}.acf", library / f"appmanifest_{app}.acf")
        ready = self.work / "ready"
        start = "$resume = $" + str(resume).lower() + "\n"
        start += "$speed = " + ("$null" if speed is None else f"'{speed}'") + "\n"
        with self.start_shell(start + r"& (Join-Path $env:AUTOBOUND_ROOT 'tests\checks\player_process.ps1')") as child:
            try:
                deadline = time.monotonic() + 20
                while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
                    time.sleep(.05)
                if not ready.exists():
                    self.fail(child.communicate(timeout=2)[0])
                source = Path(ready.read_text(encoding="utf8"))
                self.assertTrue(source.is_relative_to(self.work / "AutoBound"))
                self.assertEqual({p.name for p in source.parents[2].rglob("*") if p.is_file()},
                                 {"watch.lua", "lovely.toml", "winmm.dll"})
                for name in ("dump/love/boot.lua", "dump/love/boot.lua.json", "game-dump/love/boot.lua", "log/test.log"):
                    path = source.parents[1] / "lovely" / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("fixture", encoding="utf8")
                if close_tab:
                    # A second launcher sees the installation lock even before
                    # Steam has reported the running game.
                    second = self.shell(r"""
$env:TEMP = $env:TMP = $PWD.Path
function Get-Process { param($Name) }
& $watch -GameDir '.\steamapps\common\Slotbound' -SteamExe '.\missing.exe'
if ($LASTEXITCODE -ne 1) { throw 'Expected the second launcher to stop' }
exit 0
""")
                    self.assertIn("Another AutoBound launcher", second)
                    name = source.parents[2].name.removeprefix("play-")
                    with open("\\\\.\\pipe\\" + name, "wb", buffering=0) as pipe:
                        pipe.write(b"[choice] W0 | Manual control\n")
                        child.kill()
                        child.wait(timeout=5)
                        with self.assertRaises(OSError):
                            pipe.write(b"\n")
                else:
                    LiveControls().play(setup, program=source.read_text(encoding="utf8"), reason=None)
                output, _ = child.communicate(timeout=15)
                self.assertTrue((game / "winmm.dll").exists(), output)
            finally:
                if child.poll() is None:
                    child.kill()
                (self.work / "running").unlink(missing_ok=True)
            if not close_tab:
                self.assertEqual(child.returncode, 1 if resume else 0, output)
        self.shell(r"""
$worker = Get-Process -Id ([int](Get-Content -LiteralPath '.\worker' -Raw)) -ErrorAction SilentlyContinue
if ($worker -and !$worker.WaitForExit(15000)) { throw 'Cleanup worker did not exit' }
exit 0
""")
        self.assertFalse((game / "winmm.dll").exists(), output)
        self.assertFalse(list((self.work / "AutoBound").iterdir()))
        self.assertFalse((self.work / "runs").exists())
        return output

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_console_pipe_and_cleanup_in_an_isolated_library(self):
        output = self.play_in_fixture(setup="makeNativeSave()")
        self.assertIn("Starting Stage 1 Endless at wave 1", output)
        self.assertIn("Replacing the existing Stage 1 save", output)
        self.assertNotIn("If prompted", output)
        self.assertIn("Showing the in-game cursor", output)
        self.assertNotIn("Accelerated game clock", output)
        for tag in ("[choice]", "[progress]", "[stop]", "[blocked]"):
            self.assertNotIn(tag, output)
        for line in ("Stage 1 Endless", "W1 | HP 7", "Bought ", "Stopped (horizon) at W2", "Cleanup will run automatically."):
            self.assertIn(line, output)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_explicit_acceleration_warns_before_play(self):
        output = self.play_in_fixture(speed=100)
        self.assertIn("Accelerated game clock (100x target)", output)
        self.assertLess(output.index("Not ranked"), output.index("W1 | HP 7"))

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_maximum_speed_is_identified_in_the_console(self):
        output = self.play_in_fixture(speed="max")
        self.assertIn("Accelerated game clock (maximum speed)", output)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_closing_the_tab_still_cleans_up_after_game_exit(self):
        self.play_in_fixture(close_tab=True)

    def test_interrupted_session_requires_file_identity_and_matching_contents(self):
        self.shell(r"& (Join-Path $env:AUTOBOUND_ROOT 'tests\checks\loader_session.ps1')")

    def test_unknown_loader_is_untouched_and_has_a_short_message(self):
        loader = self.work / "winmm.dll"
        loader.write_bytes(b"another loader")
        message = self.shell(r"""
$env:TEMP = $env:TMP = $PWD.Path
function Get-Process { param($Name) }
& $watch -GameDir $PWD.Path -SteamExe '.\missing.exe'
if ($LASTEXITCODE -ne 1) { throw 'Expected the launcher to stop' }
exit 0
""")
        self.assertIn("AutoBound left it in place", message)
        self.assertNotIn("Exception", message)
        self.assertNotIn("Watch.ps1:", message)
        self.assertEqual(loader.read_bytes(), b"another loader")

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_missing_save_prints_one_reason_and_cleans_up(self):
        output = self.play_in_fixture(resume=True)
        self.assertIn("No Stage 1 Endless save found", output)
        self.assertEqual(output.count("Stopped (blocked)"), 1)
        self.assertNotIn("Exception", output)
        self.assertNotIn("Watch.ps1:", output)
        self.assertIn("Cleanup will run automatically.", output)

    def test_console_uses_event_tags_even_if_the_wording_changes(self):
        message = self.shell(r"""
. (Join-Path $env:AUTOBOUND_ROOT 'scripts\Console.ps1')
function Get-Process { param($Name) }
$connected = [Threading.Tasks.Task]::CompletedTask
foreach ($tag in 'stop','blocked') {
    $text = "[choice] Waiting`n`n[progress] Stopped (blocked) in display text`n[$tag] Custom message`n"
    $pipe = [IO.MemoryStream]::new([Text.Encoding]::UTF8.GetBytes($text))
    $status = Wait-AutoBoundPlayer $pipe $connected 'unused' (Get-Date) $false
    if ($status -ne $tag) { throw "Unexpected status $status" }
}
$rejected = $false
try { Read-AutoBoundMessage 'Stopped (blocked) at W1' }
catch { $rejected = $true }
if (!$rejected) { throw 'Untagged display text treated as a signal' }
""")
        self.assertEqual(message.count("Custom message"), 2)

    def test_game_open_message_has_no_stack_trace(self):
        for option in ("", "-Resume"):
            with self.subTest(option=option):
                message = self.shell(r"""
function Get-Process { param($Name) if ($Name -eq 'Slotbound') { return $true } }
& $watch -GameDir '.\does-not-exist' """ + option + """
if ($LASTEXITCODE -ne 1) { throw 'Expected a closed-game check' }
exit 0
""")
                self.assertIn("Slotbound is already running.", message)
                self.assertIn("Close it, then run AutoBound.cmd again with the same options.", message)
                self.assertIn("Lovely can load at startup.", message)
                self.assertNotIn("Exception", message)
                self.assertNotIn("Watch.ps1:", message)
                self.assertFalse(list(self.work.iterdir()))

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_skip_stand_leaves_originite_alone_and_still_plays(self):
        self.shell(r"& $watch -AssembleOnly -RunDir smoke -SkipStand -Waves 1")
        source = self.work / "smoke/mods/AutoBound/watch.lua"
        program, _, _ = assemble.compose(1, skip_stand=True)
        self.assertEqual(source.read_bytes(), program.encode())
        LiveControls().play("""
        package.loaded["src.ui.flow"].machine_select.showsStones=function()error("Visited the stand")end
        mainmenu.getOriginiteAmount=function()error("Unexpected Originite access")end
        function afterStop(calls,actions)
           assert(calls.wave==1 and spinCount==1 and actions[80]==1)
        end
        """, program=program)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_launch_modes_match_the_assembled_player(self):
        self.shell(r"""
& $watch -AssembleOnly -RunDir default -Waves 2
& $watch -AssembleOnly -RunDir native -Speed 1 -Waves 2
& $watch -AssembleOnly -RunDir accelerated -Speed 100 -Waves 2
& $watch -AssembleOnly -RunDir continued -Speed 10000 -Waves 2 -Resume
& $watch -AssembleOnly -RunDir max -Waves 2 -Speed
& $watch -AssembleOnly -RunDir later -Speed -Resume -Waves 2
foreach ($flags in @(@{Fast=$true},@{Normal=$true},@{Speed=$true;Multiplier='0'},
                     @{Speed=$true;Multiplier='-3'},@{Speed=$true;Multiplier='2.5'},@{Multiplier=25})) {
    $rejected = $false
    try { & $watch -AssembleOnly -RunDir unused @flags }
    catch { $rejected = $true }
    if (!$rejected -or (Test-Path -LiteralPath unused)) { throw 'Invalid launch options accepted' }
}
""")
        for folder, speed, resume in [("default", 1, False), ("native", 1, False),
                                      ("accelerated", 100, False), ("continued", 10000, True),
                                      ("max", None, False), ("later", None, True)]:
            run = self.work / folder
            expected, settings, _ = assemble.compose(2, speed=speed, resume=resume)
            self.assertEqual((run / "mods/AutoBound/watch.lua").read_bytes(), expected.encode())
            self.assertEqual(load(run / "manifest.json")["options"], settings)
            LiveControls().play("makeNativeSave()" if resume else "", program=expected)

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_player_resume_flag_selects_native_slot_and_rejects_old_paths(self):
        self.shell(r"""
& $watch -AssembleOnly -RunDir 'next run' -Resume -Waves 2
foreach ($name in 'latest', 'original') {
    $rejected = $false
    try { & $watch -AssembleOnly -RunDir unused -Resume $name }
    catch { $rejected = $true }
    if (!$rejected -or (Test-Path -LiteralPath unused)) { throw 'Unexpected fallback' }
}
""")
        run = self.work / "next run"
        expected, settings, _ = assemble.compose(2, resume=True)
        code = run / "mods/AutoBound/watch.lua"
        self.assertEqual(code.read_bytes(), expected.encode())
        self.assertEqual(load(run / "manifest.json")["options"], settings)
        LiveControls().play("makeNativeSave()", program=expected)
        self.assertEqual({p.name for p in run.rglob("*") if p.is_file()}, {"manifest.json", "watch.lua", "lovely.toml"})

    @unittest.skipUnless((assemble.DEFAULT_GAME / "Slotbound.dat").is_file(), "Needs Slotbound")
    def test_update_policy_and_recorded_build(self):
        # Never change the Steam install. The alternate library contains only test copies.
        library = self.work / "example library/steamapps"
        game = library / "common/Slotbound"
        game.mkdir(parents=True)
        for name in self.spec["game"]:
            shutil.copyfile(assemble.DEFAULT_GAME / name, game / name)
        app = self.spec["app"]
        updated = str(int(self.spec["build"]) + 1)
        manifest = library / f"appmanifest_{app}.acf"
        manifest.write_text(f'"appid" "{app}"\n"installdir" "Slotbound"\n"buildid" "{updated}"\n"StateFlags" "4"\n')
        steam = self.work / "Steam/steamapps"
        steam.mkdir(parents=True)
        (steam / "libraryfolders.vdf").write_text(f'"path" {json.dumps(str(library.parent))}\n', encoding="utf8")
        out = self.shell(r"""
$game = '.\example library\steamapps\common\Slotbound'
& $watch -AssembleOnly -SteamExe "$PWD\Steam\steam.exe" -RunDir metadata -Waves 2
Add-Content -LiteralPath "$game\Slotbound.dat" -Value 'content update'
& $watch -AssembleOnly -GameDir $game -RunDir content -Resume
function Assert-RejectedInstallation {
    $rejected = $false
    try { & $watch -AssembleOnly -GameDir $game -RunDir rejected }
    catch { $rejected = $true; Write-Host $_.Exception.Message }
    if (!$rejected -or (Test-Path -LiteralPath rejected)) { throw 'Unexpected assembly' }
}
$acf = (Get-ChildItem -LiteralPath '.\example library\steamapps' -Filter '*.acf').FullName
$original = Get-Content -LiteralPath $acf -Raw
Set-Content -LiteralPath $acf -Value ($original.Replace('"StateFlags" "4"', '"StateFlags" "2"'))
Assert-RejectedInstallation
Set-Content -LiteralPath $acf -Value ($original.Replace('"Slotbound"', '"Other"'))
Assert-RejectedInstallation
$catalog = (Get-Content -LiteralPath metadata\manifest.json -Raw | ConvertFrom-Json).catalog
Set-Content -LiteralPath $acf -Value ($original.Replace(([int]$catalog+1).ToString(), $catalog))
Assert-RejectedInstallation
Set-Content -LiteralPath $acf -Value $original
$archive = Join-Path $game 'Slotbound.dat'
$originalHeader = Get-Content -LiteralPath $archive -AsByteStream -TotalCount 1
function Set-TestHeader([byte]$Byte) {
    $file = [IO.File]::OpenWrite((Resolve-Path -LiteralPath $archive).Path)
    try { $file.WriteByte($Byte) } finally { $file.Dispose() }
}
Set-TestHeader 0
Assert-RejectedInstallation
Set-TestHeader $originalHeader
Add-Content -LiteralPath "$game\love.dll" -Value 'unknown engine'
Assert-RejectedInstallation
""")
        self.assertIn("newer than catalog", out)
        for folder in ("metadata", "content"):
            info = load(self.work / folder / "manifest.json")
            self.assertEqual(info["catalog"], self.spec["build"])
            self.assertEqual(info["options"]["build"], updated)
            self.assertEqual(info["game"]["Slotbound.dat"] == self.spec["game"]["Slotbound.dat"], folder == "metadata")
        self.assertIs(info["options"]["resume"], True)
        program = (self.work / "metadata/mods/AutoBound/watch.lua").read_text(encoding="utf8")
        LiveControls().play(program=program)
