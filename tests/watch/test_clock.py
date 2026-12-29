"""Exercise the shipped update hook with a deterministic LÖVE clock."""
import unittest
from pathlib import Path

from autobound.core.luajit import LuaState
from autobound.watch import assemble
from tests.watch.fixture import DLL


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class BatchClock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.programs = {
            speed: assemble.compose(speed=speed)[0].removesuffix("return true\n") + "_G.W=Watch"
            for speed in (None, 1, 2, 100, 1000, 10000)
        }

    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute(Path(__file__).with_name("scene.lua").read_text(encoding="utf8"))
        self.vm.execute("""
            now,ticks,cost,log=0,0,0,{}
            love.timer.getTime=function()return now end
            up=package.loaded["src.ui.upgrade"]
            original=function()return 1 end
            up.getBattleSpeedMultiplier=original
            function simulate(dt)
               ticks=ticks+1
               now=now+cost
               local rate=up.getBattleSpeedMultiplier()
               log[ticks]={dt=dt,rate=rate}
               if onUpdate then onUpdate(dt,rate)end
            end
            love.update=simulate
            function combat(wave,seconds)
               phase="spin"
               battlefield={baseHP=7,stage=1,mode="battle",endless={seed=22},wave={id=wave},
                            _waveTimeAcc=seconds,battleFastForwardLevel=3,battleFastForward=true}
               W.started=true
               W.b=battlefield
               W.inBattle=wave
               W.wave=wave
               W.hp=7
               W.timing={game=seconds}
               W.startedBattle=now
               W.paid={}
            end
        """)

    def launch(self, speed=100):
        self.vm.execute(self.programs[speed])
        self.vm.execute("""
            W.output=function()end
            love.run()
            W.readyAt=0
        """)

    def test_default_clock_keeps_the_cursor_and_native_updates(self):
        self.launch(1)
        self.vm.execute("""
            assert(W.speed==1 and not W.fast and W.pointer)
            assert(W.simTime==nil and love.update==simulate)
            assert(W.pointerStats)
            local card={started=40,done=false}
            ui._coreSelect={active=true,offers={1,2,3},left=card}
            W.started=true
            love.update(.007)
            assert(ticks==1 and log[1].dt==.007 and card.started==40)
            ui._coreSelect=nil
            combat(1540,120)
            battlefield.enemies={{hp=8,blindT=20}}
            love.update(.033)
            assert(ticks==2 and log[2].dt==.033 and log[2].rate==1)
            assert(up.getBattleSpeedMultiplier==original and W.clock()==now)
            W.finish("operator")
            assert(love.update==simulate)
        """)

    def test_acceleration_enables_direct_input_without_the_cursor(self):
        for speed in (None, 2, 100, 1000, 10000):
            with self.subTest(speed=speed), LuaState(DLL) as vm:
                vm.execute(Path(__file__).with_name("scene.lua").read_text(encoding="utf8"))
                vm.execute(self.programs[speed])
                vm.execute("assert(W.fast and not W.pointer and not W.pointerStats)")

    def test_maximum_uses_available_time_and_rechecks_control(self):
        self.launch(None)
        self.vm.execute("""
            combat(1350,40)
            local boss={hp=5,blindT=15}
            battlefield.enemies={boss}
            cost=.011
            function onUpdate()boss.blindT=0 end
            love.update(.000001)
            assert(ticks==3 and log[1].dt==.1 and log[1].rate==3)
            assert(log[2].dt==1/60 and log[2].rate==1)
            assert(up.getBattleSpeedMultiplier==original)
            cost=.004
            love.update(30)
            assert(ticks==11)
            cost=0
            love.update(.016)
            assert(ticks==12)
            cost=.04
            love.update(.016)
            assert(ticks==13)
        """)

    def test_maximum_yields_for_a_draw_when_idle_and_during_confirmations(self):
        self.launch(None)
        self.vm.execute("""
            cost=.0001
            love.update(.01)
            assert(ticks>=36 and ticks<40 and now<.01)
            local function once()
               local n=ticks
               love.update(.012)
               assert(ticks==n+1 and log[ticks].dt==.012)
            end
            mainmenu.exitConfirm.active=true
            once()
            mainmenu.exitConfirm.active=false
            love.handlers.keypressed("f8","f8",false)
            once()
            love.draw()
            assert(W.manual)
            once()
            love.handlers.keypressed("f9","f9",false)
            love.draw()
            assert(not W.manual)
            combat(1200,3)
            ui.pauseOverlayState={active=true}
            once()
            ui.pauseOverlayState=nil
            cost=.011
            local n=ticks
            love.update(.016)
            assert(ticks==n+3)
        """)

    def test_maximum_stops_at_defeat_and_restores_native_updates(self):
        self.launch(None)
        self.vm.execute("""
            combat(1350,40)
            battlefield.enemies={{hp=5,blindT=15}}
            cost=.001
            function onUpdate()
               if ticks==4 then
                  battlefield.gameOver=true
                  battlefield.baseHP=0
                  battlefield._waveResolvedVictory=false
               end
            end
            love.update(.01)
            assert(ticks==4 and not W.done and up.getBattleSpeedMultiplier==original)
            love.draw()
            assert(W.done and W.closed==1350 and W.hp==0 and not W.inBattle)
            assert(love.update==simulate and W.accepted==0)
            love.update(.013)
            assert(ticks==5 and log[5].dt==.013 and log[5].rate==1)
        """)

    def test_large_numeric_target_still_obeys_its_quota(self):
        self.launch(10000)
        self.vm.execute("""
            cost=.0001
            love.update(.00001)
            assert(ticks==6)
            love.update(0)
            assert(ticks==6)
        """)

    def test_time_budget_and_no_catchup_after_minimizing(self):
        self.launch()
        self.vm.execute("""
            cost=.011
            love.update(.016)
            assert(ticks==3 and log[1].dt==1/60)
            cost=0
            love.update(30)
            assert(ticks>250 and ticks<=303)
            local before=ticks
            love.update(0)
            assert(ticks==before)
        """)

    def test_confirmation_manual_control_and_pause_revert_to_real_time(self):
        self.launch()
        self.vm.execute("""
            local function once()
               local n=ticks
               love.update(.013)
               assert(ticks==n+1 and log[ticks].dt==.013 and log[ticks].rate==1)
            end
            mainmenu.exitConfirm.active=true
            once()
            mainmenu.exitConfirm.active=false
            love.handlers.keypressed("f8","f8",false)
            once()
            love.draw()
            assert(W.manual)
            once()
            love.handlers.keypressed("f9","f9",false)
            love.draw()
            assert(not W.manual)
            love.update(.01)
            assert(ticks>50)
            combat(1200,40)
            ui.pauseOverlayState={active=true}
            once()
            ui.pauseOverlayState=nil
            love.keyboard.isDown=function(key)return key=="f8"end
            once()
        """)

    def test_rate_is_local_to_late_combat_and_restored_on_error(self):
        self.launch()
        self.vm.execute("""
            combat(5,90)
            love.update(.01)
            assert(ticks>1 and log[1].rate==1 and log[1].dt==1/60)
            combat(1500,0)
            love.update(.01)
            assert(log[ticks].rate==1 and log[ticks].dt==1/60)
            battlefield._waveTimeAcc=120
            battlefield.enemies={{hp=5,blindT=30}}
            love.update(.02)
            assert(log[ticks].rate>1 and log[ticks].dt<=.1)
            assert(up.getBattleSpeedMultiplier==original and battlefield.battleFastForwardLevel==3)
            function onUpdate()error("native failure")end
            local ok,why=pcall(love.update,.02)
            assert(not ok and why:find("native failure",1,true))
            assert(W.done and up.getBattleSpeedMultiplier==original and love.update==simulate)
        """)

    def test_late_battle_rechecks_fresh_threats_inside_the_same_frame(self):
        self.launch()
        self.vm.execute("""
            combat(1350,40)
            local boss={hp=500,blindT=15}
            local add={hp=0,blindT=0}
            battlefield.enemies={boss,add}
            function onUpdate()
               if ticks==1 then add.hp=2 end
               if ticks==2 then add.hp=0;boss.blindT=3 end
               if ticks==3 then boss.blindT=5 end
               if ticks==4 then boss.blindT=0 end
            end
            love.update(.03)
            assert(log[1].dt==.1 and log[1].rate==3)
            assert(log[2].dt==1/60 and log[2].rate==1)
            assert(log[3].dt==3/60 and log[3].rate==1)
            assert(log[4].dt==.1 and log[4].rate==1)
            assert(log[5].dt==1/60 and log[5].rate==1)
            assert(up.getBattleSpeedMultiplier==original)
        """)

    def test_battle_status_counts_living_actors_and_excludes_dead_enemies(self):
        self.launch(1)
        self.vm.execute("""
            combat(1209,10)
            local follower={isShadowMinion=true,alive=true,hp=10}
            battlefield.allies={follower,{alive=true,hp=5},{isShadowMinion=true,alive=false,hp=10}}
            battlefield.enemies={{hp=40,maxhp=80},{hp=20,maxhp=120},{hp=0,maxhp=900}}
            local line
            W.output=function(msg)line=msg end
            W.drive()
            assert(line:find("followers 1 | enemies 2 | enemy HP 30.000%",1,true))
            follower.hp=0
            battlefield.enemies[2].hp=0
            now=now+3
            W.drive()
            assert(line:find("followers 0 | enemies 1 | enemy HP 50.000%",1,true))
            assert(not line:find("stall"))
            battlefield.enemies[1].maxhp=nil
            now=now+3
            W.drive()
            assert(line:find("enemies 1")and not line:find("enemy HP"))
            battlefield.mode="spin"
            W.status("finished",true)
            assert(not line:find("followers"))
        """)

    def test_stall_warning_follows_each_enemy_without_interrupting_play(self):
        self.launch()
        self.vm.execute("""
            combat(1271,0)
            local a,b={hp=94054,maxhp=100000},{hp=91973,maxhp=100000}
            battlefield.enemies={a,b}
            local line
            W.output=function(msg)line=msg end
            local function sample(seconds,warning)
               battlefield._waveTimeAcc=seconds
               now=now+3
               W.drive()
               assert((line:find("Possible stall",1,true)~=nil)==warning,line)
               assert(W.inBattle==1271 and W.accepted==0 and not W.manual and not W.done)
            end
            sample(12,false)
            sample(412,false)
            sample(612,false)
            a.hp=a.hp-.1
            sample(813,false)
            battlefield.enemies[3]={isSoulSplit=true,hp=100000,maxhp=100000}
            sample(1013,true)
            battlefield.enemies[3]=nil
            a.hp=a.hp-100
            b.hp=b.hp+100
            sample(1016,false) -- Same total HP, different actors taking damage.
            battlefield.enemies[1]={hp=a.hp,maxhp=a.maxhp}
            sample(1400,false)
            sample(1701,true)
            battlefield.allies={{isShadowMinion=true,alive=true,hp=5}}
            sample(1800,false)
            battlefield.allies={}
            sample(2200,false)
            W.pause("Testing manual control")
            assert(not line:find("Possible stall"))
            W.manual=nil
            sample(2700,false)
            sample(3001,true)
            battlefield.enemies={}
            sample(3004,false)
        """)

    def test_stalled_boss_is_visible_through_new_summons(self):
        self.launch()
        self.vm.execute("""
            combat(1570,420)
            local boss={kind="Grimwolf Orc",isBoss=true,hp=400,maxhp=1000}
            local soul={isSoulSplit=true,isBoss=true,hp=1000,maxhp=1000}
            battlefield.enemies={boss,soul}
            local line
            W.output=function(msg)line=msg end
            local function sample(at,warn)
               battlefield._waveTimeAcc=at
               now=now+3
               W.drive()
               assert((line:find("Possible stall",1,true)~=nil)==warn,line)
               assert(not W.manual and not W.done and W.accepted==0)
            end
            sample(420,false)
            battlefield.enemies[3]={hp=500,maxhp=500}
            sample(570,false)
            assert(line:find("enemies 2 | enemy HP 60.000% | boss HP 40.000% (Grimwolf Orc)",1,true),line)
            battlefield.enemies[4]={hp=500,maxhp=500}
            sample(720,true)
            assert(line:find("enemy HP 70.000% | boss HP 40.000%",1,true),line)
            boss.hp=399
            sample(730,false)
            battlefield.enemies[1]={isBoss=true,hp=399,maxhp=1000}
            sample(1040,false) -- a different boss, even at the same HP
            sample(1340,true)
            battlefield.enemies[1].hp=0
            sample(1350,false)
            assert(not line:find("boss HP"))
        """)

    def test_boss_status_tracks_the_overlord_holder_through_death_and_revival(self):
        self.launch(1)
        self.vm.execute("""
            combat(1680,480)
            local support={symbol="A",grade="prism",owner="A09",level=60,imprints={}}
            local lead={symbol="A",grade="prism",owner="A09",level=55,imprints={{id="overlord",level=5}}}
            local line
            W.output=function(msg)line=msg end
            local _,slot=W.lineup({support,{follower=true},lead})
            assert(slot==3)
            W.recruiterSlot=slot
            local actor={rosterIndex=slot,hp=1,alive=true}
            local boss={hp=10,maxhp=10,isBoss=true,stunT=90}
            battlefield.allies={actor,{rosterIndex=1,hp=10,alive=true}}
            battlefield.enemies={boss}
            W.status("battle",true)
            assert(line:find("boss Blind 0.00s | recruiter alive",1,true))
            actor.hp=0
            W.status("battle",true)
            assert(line:find("recruiter down",1,true))
            battlefield.allies[1]={rosterIndex=slot,hp=3,alive=true}
            boss.blindT=2.5
            W.status("battle",true)
            assert(line:find("boss Blind 2.50s | recruiter alive",1,true))
            _,W.recruiterSlot=W.lineup({support})
            W.status("battle",true)
            assert(not line:find("recruiter"))
        """)

    def test_manual_resume_keeps_the_recruiter_only_in_the_same_battle(self):
        self.launch(None)
        self.vm.execute("""
            combat(1680,480)
            battlefield.rosterUnits={}
            W.closed=1679
            W.recruiterSlot=2
            for _,wave in ipairs({1680,1681})do
               love.handlers.keypressed("f8","f8",false)
               love.draw()
               assert(W.manual)
               battlefield.wave.id=wave
               love.handlers.keypressed("f9","f9",false)
               love.draw()
               assert(not W.manual and W.inBattle==wave)
               assert(W.recruiterSlot==(wave==1680 and 2 or nil))
            end
        """)

    def test_first_settlement_yields_to_render_and_never_restarts_on_defeat(self):
        self.launch()
        self.vm.execute("""
            combat(1300,82)
            W.recruiterSlot=2
            function onUpdate()
               battlefield.gameOver=true
               battlefield.baseHP=0
               battlefield._waveResolvedVictory=false
            end
            love.update(.05)
            assert(ticks==1 and W.inBattle and not W.done)
            assert(up.getBattleSpeedMultiplier==original)
            love.draw()
            assert(W.done and not W.inBattle and W.closed==1300 and W.hp==0)
            assert(not W.recruiterSlot)
            assert(love.update==simulate and W.accepted==0)
        """)

    def test_delayed_receipt_never_sends_again_or_throttles_every_frame(self):
        self.launch()
        self.vm.execute("""
            combat(300,12)
            battlefield.mode="spin"
            W.inBattle=nil
            local calls=0
            W.issue("absorb_mode","absorb",{enabled=true},function()
               if ticks>=10 then return {enabled=true}end
            end,nil,nil,nil,function()calls=calls+1 end)
            W.poll()
            assert(calls==1 and W.pending.up)
            love.update(.02)
            -- A batch may continue after a roster receipt to let the game
            -- finish updating its spin eligibility before the next draw.
            assert(W.accepted==1 and calls==1 and not W.pending and ticks>10)
            -- Promotions have a delayed, draw-dependent receipt.
            W.pending={name="promote",up=W.frame}
            love.update(.02)
            local n=ticks
            love.update(.02)
            assert(ticks>n+10)
        """)

    def test_stunned_boss_needs_blind_even_outside_gatekeeper_waves(self):
        self.launch(None)
        self.vm.execute("""
            combat(1680,480)
            local boss={hp=1,isBoss=true,stunT=90,blindT=0}
            local soul={hp=1,isBoss=true,isSoulSplit=true}
            battlefield.enemies={boss,soul}
            local blind={3,5,9,13,0}
            cost=.0051
            function onUpdate()boss.blindT=blind[ticks]end
            love.update(.01)
            assert(ticks==6)
            assert(log[1].dt==1/60 and log[1].rate==1)
            assert(log[2].dt==3/60 and log[2].rate==1)
            assert(log[3].dt==.1 and log[3].rate==1)
            assert(log[4].dt==.1 and log[4].rate==2)
            assert(log[5].dt==.1 and log[5].rate==3)
            assert(log[6].dt==1/60 and log[6].rate==1)
        """)

    def test_boss_and_summons_use_the_least_protected_target(self):
        self.launch(100)
        self.vm.execute("""
            combat(1570,480)
            local boss={hp=5,isBoss=true,stunT=90}
            local add={hp=1,stunT=15}
            battlefield.enemies={add,boss}
            function onUpdate()
               if ticks==1 then boss.blindT=15 end
               if ticks==2 then add.stunT=0 end
               if ticks==3 then add.stunT=15;W.wave=1600 end
               if ticks==4 then add.hp=0 end
               if ticks==5 then W.wave=1570;boss.hp=0;add.hp=1 end
            end
            love.update(.05)
            assert(log[1].dt==1/60 and log[1].rate==1)
            assert(log[2].dt==.1 and log[2].rate==3)
            assert(log[3].dt==1/60 and log[3].rate==1)
            assert(log[4].dt==1/60 and log[4].rate==1)
            assert(log[5].dt==.1 and log[5].rate==3)
            assert(log[6].dt==.1 and log[6].rate==3)
        """)

    def test_stun_accelerates_crowds_but_does_not_cover_gate_casts(self):
        self.launch()
        self.vm.execute("""
            combat(1301,40)
            local a={hp=5,blindT=0,stunT=10}
            local b={hp=4,blindT=10,stunT=0}
            battlefield.enemies={a,b}
            function onUpdate()
               if ticks==1 then a.stunT=2 end
               if ticks==2 then a.stunT=1 end
               if ticks==3 then a.stunT=0 end
               if ticks==4 then W.wave=1350;a.stunT=60 end
            end
            love.update(.05)
            assert(log[1].dt==.1 and log[1].rate==3)
            assert(log[2].dt==.1 and log[2].rate==2)
            assert(log[3].dt==.1 and log[3].rate==1)
            assert(log[4].dt==1/60 and log[4].rate==1)
            assert(log[5].dt==1/60 and log[5].rate==1)
        """)

    def test_temporary_soul_is_not_a_second_threat_or_another_health_bar(self):
        self.launch()
        self.vm.execute("""
            combat(1400,480)
            local body={hp=30,maxhp=100,blindT=13}
            battlefield.enemies={body,{hp=100,maxhp=100,isSoulSplit=true}}
            local line
            W.output=function(msg)line=msg end
            W.status("battle",true)
            assert(line:find("enemies 1 | enemy HP 30.000%",1,true),line)
            function onUpdate()body.blindT=0 end
            love.update(.01)
            assert(log[1].dt==.1 and log[1].rate==3)
            assert(log[2].dt==1/60 and log[2].rate==1)
        """)

    def test_late_crowd_uses_fine_steps_only_during_gaps_in_control(self):
        self.launch()
        self.vm.execute("""
            combat(999,40)
            local loose={hp=1,stunT=.99}
            battlefield.enemies={{hp=5,blindT=15},loose}
            function onUpdate()
               if ticks==1 then W.wave=1001 end
               if ticks==2 then loose.blindT=1 end
               if ticks==3 then loose.blindT=0 end
               if ticks==4 then loose.hp=0 end
            end
            love.update(.05)
            assert(log[1].dt==3/60 and log[1].rate==1)
            assert(log[2].dt==1/60 and log[2].rate==1)
            assert(log[3].dt==.1 and log[3].rate==1)
            assert(log[4].dt==1/60 and log[4].rate==1)
            assert(log[5].dt==.1 and log[5].rate==3)
        """)

    def test_only_the_unfinished_three_card_reveal_uses_simulated_time(self):
        self.launch()
        self.vm.execute("""
            combat(10,0)
            W.inBattle=nil
            battlefield.mode="spin"
            local right={done=false,started=30}
            local h={active=true,offers={{},{},{}},right=right,mid={done=true,started=28}}
            ui._coreSelect=h
            ui._shopModeLockUntil=33
            love.update(.02)
            assert(math.abs(30-right.started-W.clock()*.99)<.000001)
            assert(not right.done and h.mid.started==28 and ui._shopModeLockUntil==33 and not W.pending)
            right.started=35
            W.manual=true
            love.update(.02)
            W.manual=nil
            right.done=true
            love.update(.02)
            right.done=false
            h.mode="detail"
            love.update(.02)
            h.mode=nil
            h.offers[3]=nil
            love.update(.02)
            assert(right.started==35)
            h.offers[3]={}
            love.update(.02)
            assert(right.started<34 and not right.done)
        """)

    def test_spin_yields_until_a_native_update_after_the_last_intake(self):
        self.launch()
        self.vm.execute("""
            combat(49,0)
            battlefield.mode="spin"
            W.inBattle=nil
            local t={lastIntake=W.clock()}
            local checked=0
            W.grid=function()checked=checked+1 end
            assert(W.spin(t,false)and W.waitLabel=="settling absorption")
            assert(checked==0 and not W.pending)
            love.update(.01)
            assert(W.spin(t,false)and W.waitLabel=="reel display")
            assert(checked==1 and not W.pending)
        """)

    def test_section_cooldown_is_a_wall_clock_deadline(self):
        self.launch()
        self.vm.execute("""
            ui._shopModeLockUntil=.4
            love.update(.02)
            assert(W.clock()>.4 and not W.sectionReady())
            now=.4
            assert(W.sectionReady())
        """)
