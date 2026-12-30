"""Exercise the live Seraph formation without changing archived simulator rules."""
import unittest

from autobound.core.luajit import LuaState
from autobound.watch.assemble import compose
from tests.watch.fixture import DLL, source


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Prism(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = compose()[0].split("-- Watch/00_context.lua")[0] + "E=Expedition"

    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute(self.policy)
        self.vm.execute("""
        F,V,T=E.pilot,E.vanguard,E.transfer
        function mark(id,n)return {id=id,level=n or 5}end
        function add(sym,grade,owner,lv,list,cost)
           local id=1
           for _,u in ipairs(v.units)do id=math.max(id,u.id+1)end
           local u={id=id,symbol=sym,grade=grade,level=lv or 1,rank=owner and 3 or 1,
                    owner=owner,awakened=owner and 1 or 0,traits={},imprints=list or {}}
           if cost==0 then u.traits={{id="14"}}elseif cost==2 then u.traits={{id="32"}}end
           u.signature=T.signature(u)
           table.insert(v.units,u)
           v.used=v.used+T.cost(u)
           return u
        end
        function trained(lv,cost)
           return add("A","prism","A09",lv or 32,
               {mark("earthquake"),mark("blind"),mark("relentless"),mark("volley"),mark("transfer")},cost)
        end
        function old()
           return add("A","advanced","A03",25,{mark("earthquake",1),mark("blind")})
        end
        function field()
           v={units={},used=0,limit=8,gear={},wave=160,harvest=true,guard=true,knight=true,bastion=true,
              seal=true,double=true,hammer=true,price=100,gold=300,grid="WWWDDSAAA"}
           v.context=V.context(v.wave,{},false,{})
           phantom=add("W","prism","W09",711,{mark("majesty"),mark("earthquake")})
           lead=add("A","prism","A09",310,
               {mark("overlord"),mark("majesty"),mark("execute"),mark("transfer",4),mark("relentless")})
        end
        function settled(heavy)
           field()
           if heavy then phantom.traits={{id="32"}};v.used=v.used+1 end
           for i=1,heavy and 5 or 6 do trained(35+i)end
           for i=1,4 do table.insert(v.units,{id=#v.units+1,follower=true})end
           v.wave=1001
           v.context=V.context(v.wave,{},false,{})
           for _,id in ipairs(E.menus.offers.items)do v.context.gear[id]=E.menus.items[id].max end
        end
        function specialists(heavy)
           settled(heavy)
           local last=heavy and 7 or 8
           local soul,eclipse,partner=v.units[3],v.units[last-1],v.units[last]
           eclipse.owner="A10"
           partner.owner,partner.grade=heavy and "A06"or "D04",heavy and "rare"or "advanced"
           partner.symbol=heavy and "A"or "D"
           partner.signature=nil
           partner.signature=T.signature(partner)
           partner.imprints={mark("earthquake"),mark("blind")}
           if heavy then partner.imprints[3]=mark("relentless")end
           soul.imprints[4]=mark("soul_split")
           phantom.imprints={mark("chain"),mark("earthquake"),mark("lifesteal"),mark("volley"),mark("transfer")}
           return soul,eclipse,partner
        end
        function cardsFor(u)
           local cards={}
           for id,code in pairs(E.book.classes)do
              if E.book.forms[code].parent==T.form(u).code then
                 table.insert(cards,{class=id,trait="07",locked=false})
              end
           end
           assert(#cards==2)
           table.sort(cards,function(a,b)return E.book.classes[a.class]<E.book.classes[b.class]end)
           return cards
        end
        field()
        """)

    def test_leveling_pauses_only_for_a_complete_line_and_restarts_at_1001(self):
        self.vm.execute("""
        local function ready()return F.finishedTraining(F.roster(v))end
        assert(not ready())
        for _,heavy in ipairs({false,true})do
           settled(heavy)
           v.wave,v.context.wave=1000,1000
           v.context.boss=true
           phantom.imprints={mark("majesty",1),mark("earthquake"),mark("lifesteal"),mark("volley"),mark("transfer")}
           lead.awakened,phantom.awakened=3,3
           lead.level=9999
           assert(not ready())
           lead.level=10000
           assert(ready() and v.units[3].awakened==1)
           local function reject(obj,key,value)
              local old=obj[key]
              obj[key]=value
              assert(not ready(),key)
              obj[key]=old
              assert(ready())
           end
           reject(lead,"awakened",2)
           reject(phantom,"awakened",2)
           reject(lead.imprints[4],"level",3)
           reject(phantom.imprints[3],"level",4)
           reject(v.units[3].imprints[2],"level",4)
           reject(v.units[3].imprints[5],"level",4)
           reject(v.context,"pressure",true)
           reject(v.context.gear,E.menus.offers.items[1],0)
           reject(v.units[#v.units],"leaves",1000)
           reject(v.units,#v.units,nil)
           v.wave,v.context.wave,v.context.boss=1001,1001,false
           assert(not ready())
           v.wave,v.context.wave,v.context.boss=1010,1010,true
           assert(not F.roster(v).search and not ready())
        end
        """)

    def test_leveling_can_pause_again_only_after_the_final_hands(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           local soul,eclipse,partner=specialists(heavy)
           lead.level,lead.awakened,phantom.awakened=10000,3,3
           lead.imprints[5]=mark("earthquake")
           for i=4,heavy and 5 or 6 do v.units[i].imprints[4]=mark("bash")end
           local function ready()return F.finishedTraining(F.roster(v))end
           assert(ready())
           for _,m in ipairs({soul.imprints[4],eclipse.imprints[4],partner.imprints[2],
                             phantom.imprints[1],phantom.imprints[5],lead.imprints[5],v.units[4].imprints[4]})do
              m.level=4
              assert(not ready(),m.id)
              m.level=5
           end
           assert(ready())
           add("A","normal",nil,nil,nil,0)
           assert(not ready())
        end
        """)

    def test_resume_transfer_four_upgrades_supports_without_replacing_their_marks(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           local soul,eclipse,partner=specialists(heavy)
           lead.level,lead.awakened,phantom.awakened=10000,3,3
           lead.imprints[5]=mark("earthquake")
           local line={soul,eclipse}
           for i=4,heavy and 5 or 6 do
              v.units[i].imprints[4]=mark("bash")
              table.insert(line,v.units[i])
           end
           for _,u in ipairs(line)do u.imprints[5].level=4 end
           local spare=add("A","prism")
           local arrow=add("A","normal")
           local team=F.roster(v)
           assert(not team.keep[spare.id] and team.keep[partner.id] and not team.exchange)
           assert(F.absorb(v,team,arrow.id,false).receiver==lead.id)
           assert(table.remove(v.units)==arrow)
           assert(table.remove(v.units)==spare)
           v.used=v.used-T.cost(arrow)-T.cost(spare)
           for i=1,#line do
              local t=F.roster(v)
              assert(t.task=="transfer" and t.target=="M" and not F.finishedTraining(t))
              for _,u in ipairs(line)do assert(t.keep[u.id]=="support")end
              local mage=add("M","normal")
              t=F.roster(v)
              local a=F.absorb(v,t,mage.id,false)
              local host=v.units[a.receiver]
              assert(host~=lead and host~=phantom and T.mark(host,"transfer")==4)
              local op,slot=F.imprint(host,mage,a.imprints,v.context)
              assert(not op and not slot)
              local after=T.apply(host,mage,op,slot)
              host.level,host.imprints=after.level,after.imprints
              assert(T.mark(host,"transfer")==5 and F.trained(host))
              assert(table.remove(v.units)==mage)
              v.used=v.used-T.cost(mage)
           end
           assert(T.mark(soul,"soul_split")==5 and T.mark(eclipse,"volley")==5)
           for i=3,#line do assert(T.mark(line[i],"bash")==5)end
           assert(T.mark(lead,"transfer")==4 and T.mark(phantom,"transfer")==5)
           assert(F.finishedTraining(F.roster(v)))
        end
        """)

    def test_fresh_turn_checks_before_stones_and_keeps_battle_admission(self):
        for speed in (1, None):
            with self.subTest(speed=speed):
                self.vm.execute(source("scene.lua"))
                self.vm.execute(compose(speed=speed)[0].removesuffix("return true\n") + """
                settled()
                phantom.imprints={mark("majesty",1),mark("earthquake"),mark("lifesteal"),mark("volley"),mark("transfer")}
                lead.level,lead.awakened,phantom.awakened=10000,3,3
                local b={mode="spin",stage=1,endless={seed=7},wave={id=999},baseHP=7,rosterUnits={},rosterSymbols={}}
                for i,u in ipairs(v.units)do
                   local picks={}
                   for j=1,u.awakened or 0 do picks[j]=j end
                   b.rosterUnits[i]={sym=u.symbol,grade=u.grade,rank=u.rank,absorbLV=u.level,
                      awakening={unitId=u.owner,selected=picks},imprints=u.imprints,x=0,y=0,
                      isShadowMinion=u.follower,kind="Guard"}
                   b.rosterSymbols[i]=u.symbol or "ENEMY_Guard"
                end
                battlefield,phase,coins,spinsLeft,spinsInWave,freeSpinCredits=b,"spin",1000,6,0,0
                slot={grid={{"W","W","W"},{"A","A","A"},{"D","D","D"}}}
                ui={_spinPrice=100,_itemPurchased={},_equippedCoreRects={}}
                for i,id in ipairs(E.menus.offers.items)do ui._itemPurchased[i]={id=id,level=v.context.gear[id]}end
                for i,id in ipairs(E.menus.offers.targets)do ui._equippedCoreRects[i]={inst={id=id}}end
                W.started,W.b,W.limit,W.hp,W.wave,W.closed=true,b,8,7,1000,999
                local ready,action=true
                function __slotCanStartBattleNow()return ready end
                W.output=function()end
                W.stone=function()action="train";return true end
                W.issue=function(name,key,data)
                   if name=="place"then
                      W.turn.placed[data.id]=true
                   else
                      assert(name=="battle" and key=="ready" and data.paid==8,name)
                      action=name
                   end
                end
                local function step(expected)
                   W.turn,action=nil,nil
                   for i=1,15 do
                      W.drive()
                      if action then break end
                   end
                   assert(action==expected,tostring(action))
                end
                step("battle")
                local core=table.remove(ui._equippedCoreRects)
                step("train")
                table.insert(ui._equippedCoreRects,core)
                for _,key in ipairs({"spinsInWave","freeSpinCredits"})do
                   _G[key]=1
                   step("train")
                   _G[key]=0
                end
                ready=false
                step("train")
                ready=true
                W.hp=6
                step("train")
                W.hp=7
                W.pressure=true
                step("train")
                W.pressure=false
                step("battle")
                W.inBattle,W.paid,W.startedBattle,b.wave.id=1000,{},0,1000
                W.observe()
                assert(W.wave==1001 and not W.turn)
                W.drive()
                assert(action=="train")
                """)

    def test_spawn_growth_breaks_fresh_ties_only(self):
        self.vm.execute("""
        table.remove(v.units,2)
        v.used=1
        local plain=add("A","prism")
        local xp=add("A","prism")
        local luck=add("A","prism")
        xp.traits={{id="24"}}
        luck.traits={{id="23"}}
        local choices={{sym="A",grade="prism",trait="24"},{sym="A",grade="prism",trait="23"}}
        assert(F.omen(choices,v.units)==2)
        choices[2].locked=true
        assert(F.omen(choices,v.units)==1)
        for _,lv in ipairs({10,50,95})do
           phantom.level=lv
           local t=F.roster(v)
           assert(t.seraph==luck and t.keep[luck.id]and not v.firstArcher)
        end
        luck.traits={}
        assert(F.roster(v).seraph==xp)
        plain.level=2
        assert(F.roster(v).seraph==plain)
        plain.imprints={mark("overlord",1)}
        xp.level=101
        assert(F.roster(v).seraph==plain)
        """)

    def test_scoped_awakening_and_rank_three_preferences(self):
        self.vm.execute("""
        local support=trained()
        for _,hand in ipairs({{"A04","A24","A25"},{"A25","A24","A04"}})do
           assert(hand[F.awaken(hand,lead)]=="A04")
           assert(hand[F.awaken(hand,support)]=="A24")
        end
        for _,u in ipairs({lead,support})do
           assert(F.awaken({"A24","A08","A04"},u)==2)
        end
        assert(F.awaken({"D01","D12","D11"},{owner="D04"})==2)
        assert(F.awaken({"A18","A08","A07"},{owner="A06"})==2)
        assert(F.awaken({"A04","A07","A08"},{owner="A10"})==3)
        assert(F.awaken({"W12","W11","W28"},phantom)==2)
        assert(not pcall(F.awaken,{"A08","W11"},lead))
        local u=add("A","prism")
        u.rank=2
        u.form="A/prism/2.1"
        v.context.classes[u.id]=u.form
        local cards={{trait="28"},{trait="27"},{trait="07",locked=true}}
        assert(F.promotion(u,cards,v.units,v.context)==1)
        u.imprints={mark("overlord",1)}
        assert(F.promotion(u,cards,v.units,v.context)==1)
        lead.imprints={}
        assert(F.promotion(u,cards,v.units,v.context)==2)
        cards[3].locked=false
        assert(F.promotion(u,cards,v.units,v.context)==3)
        """)

    def test_recruiter_before_the_first_overlord(self):
        self.vm.execute("""
        lead.imprints={}
        local other=trained(100)
        local eclipse=add("A","prism","A10",500)
        local hand={"A24","A04"}
        assert(F.awaken(hand,lead,v.units)==2)
        assert(F.awaken(hand,other,v.units)==1)
        assert(not F.isRecruiter(eclipse,v.units))
        other.level=lead.level
        assert(F.isRecruiter(lead,{other,lead}) and not F.isRecruiter(other,v.units))
        other.level=lead.level+1
        assert(F.awaken(hand,lead,v.units)==1)
        lead.rank,lead.owner,lead.level=2,nil,600
        local cards={{trait="28"},{trait="27"}}
        v.context.classes[lead.id]=E.book.forms[E.book.owners.A09].parent
        assert(F.promotion(lead,cards,v.units,v.context)==2)
        v.context.classes[lead.id]=E.book.forms[E.book.owners.A10].parent
        assert(not F.isRecruiter(V.branch(lead,v.context.classes),v.units))
        assert(F.isRecruiter(other,v.units))
        """)

    def test_keep_recruiter_and_six_trained_supports_after_a_jackpot(self):
        self.vm.execute("""
        local line={}
        for i=1,6 do line[i]=trained(i==4 and 520 or 34)end
        for i=1,12 do add("A","prism")end
        local t=F.roster(v)
        assert(t.prism and t.hero==phantom and t.seraph==lead and #t.archers==6)
        assert(t.free==0 and t.task=="support")
        local a=F.absorb(v,t,nil,false)
        assert(a.receiver==lead.id and a.victim==9)
        for _,u in ipairs(line)do assert(t.keep[u.id]=="support")end
        for i=1,8 do assert(not F.absorb(v,t,i,false))end
        for i=1,4 do v.units[#v.units+1]={id=20+i,follower=true}end
        local l=F.line(v.units)
        assert(l.leader==lead and l.dual==6 and l.followers==4 and l.overlord==5)
        local _,finished=F.stamp({"S","W","M","H","A","D"},v.units)
        assert(not finished)
        for i=20,9,-1 do table.remove(v.units,i)end
        local _,ready=F.stamp({"S","W","M","H","A","D"},v.units)
        assert(ready)
        """)

    def test_old_controllers_stay_until_their_replacements_are_trained(self):
        self.vm.execute("""
        for i=1,4 do old()end
        for i=1,6 do add("A","prism")end
        local t=F.roster(v)
        assert(t.prism and t.task=="earthquake"and t.target=="W")
        for i=3,6 do assert(t.keep[i]=="support")end
        local nextOne=trained()
        local nextTeam=F.roster(v)
        local kept=0
        for i=3,6 do if nextTeam.keep[i]then kept=kept+1 end end
        assert(kept==3 and nextTeam.keep[nextOne.id]=="support",kept.."/"..nextTeam.free.."/"..#nextTeam.archers)
        for i=1,5 do trained()end
        t=F.roster(v)
        assert(t.task=="support"and #t.archers==6)
        for i=3,6 do assert(not t.keep[i])end
        """)

    def test_zero_and_double_cost_units_and_a_reserved_bloodline_donor(self):
        self.vm.execute("""
        lead.imprints={mark("majesty"),mark("execute"),mark("transfer",4),mark("relentless")}
        local free=trained(31,0)
        local heavy=trained(37,2)
        for i=1,3 do trained()end
        local d=add("D","normal")
        local t=F.roster(v)
        assert(t.prism and t.seraph==lead and t.task=="first_recruit"and t.target=="D")
        assert(t.keep[free.id]and t.keep[heavy.id]and t.free==0 and t.saved.D==d)
        local plan=F.supply(v,t)
        assert(plan.donor==d.id and not F.absorb(v,t,nil,true))
        local a=F.absorb(v,t,V.redeem(t,plan),false)
        assert(a.victim==d.id and a.receiver==lead.id and a.reason=="reserve")
        """)

    def test_do_not_wait_for_an_unaffordable_fifth_support(self):
        self.vm.execute("""
        lead.imprints[3].level=2
        for i=1,3 do trained(34,2)end
        local t=F.roster(v)
        assert(t.free==0 and #t.archers==3 and t.task=="execute")
        """)

    def test_missing_marks_go_to_the_right_fighter(self):
        self.vm.execute("""
        local missing=trained()
        for i=1,4 do trained()end
        for _,case in ipairs({{"overlord","D","prism","first_recruit",lead},
                              {"majesty","W","prism","aura",lead},
                              {"execute","D","rare","execute",lead},
                              {"relentless","D","normal","relentless",lead},
                              {"transfer","M","normal","transfer",lead},
                              {"earthquake","W","legendary","earthquake",missing},
                              {"blind","A","advanced","blind",missing},
                              {"relentless","D","normal","relentless",missing},
                              {"volley","A","normal","volley",missing},
                              {"transfer","M","normal","transfer",missing}})do
           local key,sym,grade,task,u=unpack(case)
           local level,pos=T.mark(u,key)
           local removed=table.remove(u.imprints,pos)
           local d=add(sym,grade)
           local t=F.roster(v)
           assert(t.target==sym and t.task==task,task.."/"..t.task)
           local a=F.absorb(v,t,d.id,false)
           assert(a.victim==d.id and a.receiver==u.id,key)
           table.insert(u.imprints,pos,removed)
           table.remove(v.units)
           v.used=v.used-T.cost(d)
        end
        """)

    def test_earthquake_is_distributed_before_reducing_the_cooldown(self):
        self.vm.execute("""
        local a,b=trained(),trained()
        for i=1,4 do trained()end
        local m=table.remove(a.imprints,1)
        b.imprints[1].level=1
        local d=add("W","legendary")
        local t=F.roster(v)
        assert(t.target=="W"and t.task=="earthquake")
        assert(F.absorb(v,t,nil,true).receiver==a.id)
        m.level=2
        table.insert(a.imprints,1,m)
        t=F.roster(v)
        assert(F.absorb(v,t,nil,true).receiver==b.id)
        m.level=5;b.imprints[1].level=5
        phantom.imprints[2].level=4
        t=F.roster(v)
        assert(t.task=="earthquake"and F.absorb(v,t,nil,true).receiver==phantom.id)
        phantom.imprints[2].level=5
        assert(F.roster(v).task=="support")
        """)

    def test_scope_replaces_the_shared_reload_in_new_runs(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local hand={held=E.menus.offers.targets,cards={{id="38",cost=4,available=true},{id="15",cost=4,available=true}},
                    price=1,step=4,order=1,essence=10}
        local c=v.context
        local buy=F.shop(hand,v.units,c)
        assert(buy.id=="15"and buy.pos==2)
        c.gear["15"]=1
        assert(F.shop(hand,v.units,c).id=="15")
        c.gear["15"]=2
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear={["38"]=2}
        assert(F.shop(hand,v.units,c).kind=="leave")
        assert(hand.cards[1].available and hand.cards[2].available)
        """)

    def test_omen_distinguishes_supports_from_the_recruiter(self):
        self.vm.execute("""
        local other={sym="W",grade="prism"}
        local support={sym="A",grade="prism"}
        local recruit={sym="D",grade="prism"}
        local markA={sym="A",grade="advanced"}
        local markW={sym="W",grade="legendary"}
        local rare={sym="S",grade="rare"}
        local u=trained(600)
        assert(F.omen({other,support,recruit},v.units)==2)
        lead.imprints[1].level=2
        assert(F.omen({other,support,recruit},v.units)==3)
        lead.imprints[1].level=5
        u.imprints[1].level=1
        local pos,why=F.omen({{sym="A",grade="legendary"},markW},v.units)
        assert(pos==2 and why=="earthquake")
        u.imprints[2].level=3
        assert(F.omen({rare,markA},v.units)==2)
        u.imprints[2].level=5
        old()
        assert(F.omen({rare,markA},v.units)==1)
        """)

    def test_no_redraw_for_complete_gear_or_a_reserved_heart(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local c=v.context
        c.gear={["01"]=3,["02"]=3,["51"]=2,["11"]=2,["15"]=2,["32"]=3,["44"]=1}
        local hand={held=E.menus.offers.targets,cards={{id="07",cost=1,available=true}},price=1,step=1,order=10,essence=42}
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear["48"]=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.gear["15"]=1
        assert(F.shop(hand,v.units,c).kind=="reroll")
        c.gear["15"]=nil
        c.gear["38"]=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        """)

    def test_heart_waits_for_four_recruits_and_gear_has_room(self):
        self.vm.execute("""
        for i=1,6 do trained()end
        local c=v.context
        c.gear={["01"]=3,["02"]=3,["51"]=2,["11"]=2,["38"]=2,["32"]=3,["44"]=1}
        local hand={held=E.menus.offers.targets,cards={{id="48",cost=8,available=true},{id="07",cost=1,available=true}},
                    price=1,step=4,order=1,essence=10}
        assert(F.shop(hand,v.units,c).kind=="leave"and hand.cards[2].available)
        for i=1,4 do v.units[#v.units+1]={id=8+i,follower=true}end
        c.pressure=true
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.pressure=false
        local buy=F.shop(hand,v.units,c)
        assert(buy.kind=="buy"and buy.id=="48"and buy.pos==1)
        c.gear["14"],c.gear["11"]=2,nil
        hand.heartUnlocked=false
        hand.step=1
        assert(F.shop(hand,v.units,c).kind=="leave")
        hand.heartUnlocked=true
        c.wave=100
        assert(F.shop(hand,v.units,c).kind=="leave")
        c.wave=101
        assert(F.shop(hand,v.units,c).id=="48")
        """)

    def test_five_supports_train_the_lead_before_either_exchange(self):
        self.vm.execute("""
        for _,second in ipairs({false,true})do
           settled(true)
           if second then v.units[7].owner="A10"end
           local candidate=add("A",second and "rare"or "prism")
           for n=1,5 do
              local donor=add("W","legendary")
              local t=F.roster(v)
              assert(not t.exchange and not t.search and not t.keep[candidate.id])
              assert(t.keep[3]and t.task=="lead_quake"and F.supply(v,t).target=="W")
              local a=F.absorb(v,t,donor.id,false)
              assert(a.receiver==lead.id)
              local op,slot=F.imprint(lead,donor,a.imprints,v.context)
              local out=T.apply(lead,donor,op,slot)
              lead.level,lead.imprints=out.level,out.imprints
              assert(T.mark(lead,"earthquake")==n and F.quakeLead(lead))
              assert(table.remove(v.units)==donor)
              v.used=v.used-1
              -- Rebuild from the field on a Judgement, without Chain or followers.
              local follower=table.remove(v.units,8)
              assert(follower.follower)
              v.context.judgement=true
              local normal=add("D","normal")
              t=F.roster(v)
              assert(t.leadQuake and not t.exchange)
              a=F.absorb(v,t,normal.id,false)
              assert(a.receiver==lead.id and F.imprint(lead,normal,a.imprints,v.context)=="convert")
              assert(table.remove(v.units)==normal)
              v.used=v.used-1
              table.insert(v.units,8,follower)
              v.context.judgement=false
           end
           local t=F.roster(v)
           assert(t.exchange and t.exchange.receiver==candidate.id and t.task=="earthquake")
           assert(t.leadQuake and not t.bash and not t.split)
        end
        """)

    def test_keep_the_veteran_before_and_during_terminal_waves(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           settled(heavy)
           if heavy then lead.imprints[5]=mark("earthquake")end
           v.units[7].owner="A10"
           local candidate=heavy and add("A","rare")or add("D","advanced")
           for wave=1023,1031 do
              v.wave=wave
              local gear=v.context.gear
              v.context=V.context(wave)
              v.context.gear=gear
              local t=F.roster(v)
              if wave==1024 or wave==1025 or wave==1029 or wave==1030 then
                 assert(not t.exchange and not t.search and t.keep[3]and not t.keep[candidate.id])
                 local a=F.absorb(v,t,nil,false)
                 assert(a.victim==candidate.id and t.keep[a.receiver])
              else
                 assert(t.exchange and t.exchange.receiver==candidate.id)
              end
           end
        end
        """)

    def test_late_exchanges_are_one_for_one_and_keep_four_trained_archers(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           settled(heavy)
           if heavy then lead.imprints[5]=mark("earthquake")end
           local new={}
           local second=heavy and {"A","rare","demolitionist","A06"}or {"D","advanced","frankenstein","D04"}
           for i,stage in ipairs({{"A","prism","eclipse","A10"},second})do
              local sym,grade,task,owner=unpack(stage)
              local t=F.roster(v)
              assert(t.task==task and t.target==sym and not t.exchange,task.." / "..t.task)
              assert(F.supply(v,t).task==task)
              assert(F.stone({{id="04",ready=true}},task)==1)
              local x=add(sym,grade)
              local duplicate=add(sym,grade)
              t=F.roster(v)
              local a=F.absorb(v,t,nil,false)
              assert(t.exchange and t.keep[x.id]=="support"and not t.keep[duplicate.id])
              assert(#t.archers>=4 and t.free==0)
              assert(a.receiver==x.id and a.victim==2+i and a.branch)
              assert(not F.absorb(v,t,x.id,false)and not F.absorb(v,t,a.victim,false))
              for _,u in ipairs(new)do assert(t.keep[u.id]=="support")end
              local senior=v.units[3]
              assert(senior.id==a.victim)
              local promoted=T.apply(x,senior)
              local hand=cardsFor(x)
              local request={id=x.id,branch=a.branch}
              assert(F.promotion(promoted,hand,v.units,v.context,request)==2)
              assert(v.context.classes[x.id]==request.branch)
              local final=T.promoted(T.promoted(promoted,a.branch),E.book.owners[owner])
              assert(final.owner==owner)
              table.remove(v.units)
              v.units[#v.units]=final
              table.remove(v.units,3)
              v.used=v.used-2
              table.insert(new,final)
              t=F.roster(v)
              assert(t.keep[x.id]=="support"and not t.exchange and t.task=="earthquake")
              local goal={blind=5,earthquake=5}
              if i==1 then goal.relentless,goal.volley,goal.transfer=5,5,5
              elseif heavy then goal.relentless=5 end
              for _,mat in ipairs({{"W","legendary"},{"A","advanced"},{"D","normal"},
                                    {"A","normal"},{"M","normal"}})do
                 local d=add(unpack(mat))
                 local n=goal[d.signature]or 0
                 for j=1,n do
                    t=F.roster(v)
                    a=F.absorb(v,t,d.id,false)
                    assert(a and a.receiver==x.id,task.."/"..d.signature.."/"..j)
                    local op,slot=F.imprint(final,d,a.imprints,v.context)
                    local moved=T.apply(final,d,op,slot)
                    final.level,final.imprints=moved.level,moved.imprints
                 end
                 table.remove(v.units)
                 v.used=v.used-1
              end
              for key,n in pairs(goal)do assert(T.mark(final,key)==n,key)end
              assert(#final.imprints==T.capacity(final)and T.mark(final,"timeless")==0)
              local first=table.remove(v.units,heavy and 8-i or 9-i)
              assert(first.follower)
              v.context.pressure=true
              t=F.roster(v)
              assert(t.keep[x.id]=="support"and not t.search and not t.exchange)
              v.context.pressure=false
              table.insert(v.units,heavy and 8-i or 9-i,first)
           end
           local t=F.roster(v)
           assert(t.keep[lead.id]=="seraph"and t.keep[phantom.id]=="carry")
           assert(#t.archers==5 and #t.controllers==(heavy and 5 or 6))
           add("H","rare")
           assert(not F.roster(v).exchange and t.task=="soul_split"and not t.search)
           assert(t.split.owner=="A09"and t.split~=lead and t.keep[t.split.id]=="support")
           assert(F.supply(v,t).target=="S"and F.stone({{id="04",ready=true}},t.task)==1)
        end
        """)

    def test_split_replaces_only_one_volley_and_keeps_the_recipient_on_resume(self):
        self.vm.execute("""
        settled()
        local first,eclipse,partner=v.units[3],v.units[7],v.units[8]
        eclipse.owner="A10"
        partner.owner,partner.symbol,partner.grade="D04","D","advanced"
        partner.signature=nil
        partner.signature=T.signature(partner)
        partner.imprints={mark("blind"),mark("earthquake",4)}
        local d=add("S","legendary")
        assert(d.signature=="soul_split"and not F.roster(v).split)
        local cards={{sym="A",grade="prism"},{sym="S",grade="legendary"}}
        assert(F.omen(cards,v.units,F.roster(v).task)==1)
        partner.imprints[2].level=5
        for n=1,5 do
           local t=F.roster(v)
           assert(t.split==first and t.keep[first.id]=="support"and not t.exchange)
           assert(t.task=="soul_split"and t.target=="S"and F.supply(v,t).donor==d.id)
           local pos,why=F.omen(cards,v.units,t.task)
           assert(pos==2 and why=="soul_split")
           cards[2].locked=true
           assert(F.omen(cards,v.units,t.task)==1)
           cards[2].locked=false
           local a=F.absorb(v,t,d.id,false)
           assert(a.receiver==first.id and a.victim==d.id)
           local op,i=F.imprint(first,d,a.imprints,v.context)
           if n==1 then assert(op=="replace"and first.imprints[i].id=="volley")
           else assert(not op and not i)end
           local nextUnit=T.apply(first,d,op,i)
           first.level,first.imprints=nextUnit.level,nextUnit.imprints
           assert(T.mark(first,"soul_split")==n and T.mark(first,"volley")==0)
           assert(F.trained(first)and T.mark(first,"transfer")==5)
           if n==1 then
              first.id,v.units[4].id=v.units[4].id,first.id
              for j=12,9,-1 do table.remove(v.units,j)end
           end
        end
        local t=F.roster(v)
        assert(not t.split and t.task=="support"and t.keep[first.id]=="support")
        assert(F.omen(cards,v.units,t.task)==1)
        assert(F.absorb(v,t,d.id,false).receiver==lead.id)
        local arrow=add("A","normal")
        t=F.roster(v)
        assert(F.absorb(v,t,arrow.id,false).receiver~=first.id)
        assert(t.keep[partner.id]and t.keep[eclipse.id]and T.mark(eclipse,"volley")==5)
        assert(T.mark(lead,"overlord")==5 and #t.archers==5)
        assert(t.complete)
        phantom.imprints={mark("majesty",1),mark("earthquake"),mark("transfer",4),
                          mark("lifesteal",3),mark("poison")}
        v.wave,v.context.wave=1623,1623
        for _,pair in ipairs({{"A","normal"},{"M","normal"},{"W","prism"}})do
           local extra=add(pair[1],pair[2])
           t=F.roster(v)
           local intake=F.absorb(v,t,extra.id,false)
           assert(intake.receiver==phantom.id and t.complete)
           local op,slot=F.imprint(phantom,extra,intake.imprints,v.context)
           if extra.signature=="volley"then
              assert(op=="replace"and phantom.imprints[slot].id=="poison")
           end
           phantom.imprints=T.apply(phantom,extra,op,slot).imprints
        end
        assert(T.mark(phantom,"transfer")==5 and T.mark(phantom,"majesty")==2)
        assert(T.mark(lead,"transfer")==4 and T.mark(first,"transfer")==5)

        """)

    def test_phantom_chains_after_the_second_engineer_and_soul_split(self):
        self.vm.execute("""
        settled()
        local split,eclipse,partner=v.units[3],v.units[7],v.units[8]
        eclipse.owner="A10"
        partner.owner,partner.symbol,partner.grade="D04","D","advanced"
        partner.signature=nil
        partner.signature=T.signature(partner)
        partner.imprints={mark("blind"),mark("earthquake")}
        phantom.imprints={mark("lifesteal"),mark("majesty"),mark("earthquake"),
                          mark("transfer"),mark("volley")}
        local arrow=add("A","rare")
        local crown=add("W","prism")
        local function intake(d)
           local team=F.roster(v)
           return F.absorb(v,team,d.id,false)
        end
        assert(arrow.signature=="chain" and intake(arrow).receiver==lead.id)
        split.imprints[4]=mark("soul_split",4)
        assert(intake(arrow).receiver==lead.id)
        split.imprints[4].level=5
        lead.imprints[2].level=4
        assert(intake(arrow).receiver==lead.id and intake(crown).receiver==lead.id)
        lead.imprints[2].level=5
        phantom.imprints[4].level=3
        assert(intake(arrow).receiver==lead.id)
        phantom.imprints[4].level=4
        phantom.imprints[5]=mark("poison")
        assert(intake(arrow).receiver==lead.id)
        phantom.imprints[5]=mark("volley")
        local copies={arrow}
        for n=2,5 do copies[n]=add("A","rare")end
        for n=1,5 do
           local arrow=copies[n]
           local a=intake(arrow)
           assert(a.receiver==phantom.id)
           local op,i=F.imprint(phantom,arrow,a.imprints,v.context)
           if n==1 then assert(op=="replace" and i==2)else assert(not op and not i)end
           local after=T.apply(phantom,arrow,op,i)
           phantom.level,phantom.imprints=after.level,after.imprints
           for j,u in ipairs(v.units)do
              if u==arrow then table.remove(v.units,j);v.used=v.used-1;break end
           end
           assert(T.mark(phantom,"chain")==n and T.mark(phantom,"majesty")==0)
           for _,name in ipairs({"lifesteal","earthquake","volley"})do
              assert(T.mark(phantom,name)==5)
           end
           assert(intake(crown).receiver==lead.id)
           assert(T.mark(lead,"majesty")==5 and T.mark(lead,"transfer")==4)
        end
        assert(intake(add("A","rare")).receiver==lead.id)
        local mage=add("M","normal")
        local a=intake(mage)
        assert(a.receiver==phantom.id and T.mark(phantom,"transfer")==4)
        local op,i=F.imprint(phantom,mage,a.imprints,v.context)
        phantom.imprints=T.apply(phantom,mage,op,i).imprints
        assert(T.mark(phantom,"transfer")==5 and T.mark(phantom,"chain")==5)
        -- Losing the complete status on resume must not reinstall the aura.
        partner.imprints[2].level=4
        assert(not F.roster(v).complete and intake(crown).receiver==lead.id)
        """)

    def test_early_earthquake_does_not_skip_recruiter_training(self):
        self.vm.execute("""
        settled()
        lead.imprints[5]=mark("earthquake",1)
        -- All four core marks can be present on an earlier team. An
        -- incidental fifth mark must not start the late transition.
        local early=F.roster(v)
        assert(not early.leadQuake and early.task=="relentless")
        local donor=add("D","normal")
        local a=F.absorb(v,F.roster(v),donor.id,false)
        local op,slot=F.imprint(lead,donor,a.imprints,v.context)
        assert(a.receiver==lead.id and op=="replace"and slot==5)
        assert(table.remove(v.units)==donor)
        v.used=v.used-T.cost(donor)
        phantom.imprints={mark("chain"),mark("earthquake"),mark("lifesteal"),mark("volley"),mark("transfer")}
        for i=1,4 do
           local x=lead.imprints[i]
           local target=x.level
           x.level=target-1
           assert(not F.quakeLead(lead))
           assert(not F.roster(v).leadQuake)
           x.level=target
        end
        assert(F.quakeLead(lead))
        -- A resumed hand may already have Transfer 5 or different slot order.
        lead.imprints[4].level=5
        lead.imprints[2],lead.imprints[5]=lead.imprints[5],lead.imprints[2]
        assert(F.quakeLead(lead)and not F.trained(lead,true))
        assert(F.roster(v).task=="lead_quake")
        """)

    def test_recruiter_adds_earthquake_after_chain_and_keeps_it_on_resume(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           local soul,eclipse=specialists(heavy)
           phantom.imprints[1].level=4
           local function intake(d)
              local t=F.roster(v)
              assert(t.seraph==lead and t.keep[lead.id]=="seraph")
              local a=F.absorb(v,t,d.id,false)
              assert(a.receiver==lead.id and a.victim==d.id)
              local action,slot=F.imprint(lead,d,a.imprints,v.context)
              local out,effect=T.apply(lead,d,action,slot)
              lead.level,lead.imprints=out.level,out.imprints
              assert(T.mark(lead,"overlord")==5 and T.mark(lead,"execute")==5)
              assert(T.mark(lead,"majesty")==5 and T.mark(lead,"transfer")==4)
              assert(table.remove(v.units)==d)
              v.used=v.used-T.cost(d)
              return effect.kind,slot
           end
           -- The final Phantom upgrade must still have priority.
           assert(not F.roster(v).bash and intake(add("W","advanced"))=="convert")
           assert(intake(add("W","legendary"))=="convert")
           assert(T.mark(lead,"relentless")==5 and F.trained(lead,true))
           phantom.imprints[1].level=5
           soul.imprints[4].level=4
           assert(F.roster(v).task=="soul_split"and not F.roster(v).bash)
           assert(intake(add("W","legendary"))=="convert")
           soul.imprints[4].level=5
           for n=1,5 do
              local t=F.roster(v)
              assert(t.complete and t.task=="lead_quake"and t.target=="W")
              assert(F.supply(v,t).task=="lead_quake")
              local cards={{sym="A",grade="prism"},{sym="W",grade="legendary"}}
              assert(F.omen(cards,v.units,t.task)==2)
              cards[2].locked=true
              assert(F.omen(cards,v.units,t.task)==1)
              local _,oldSlot=T.mark(lead,"relentless")
              local effect,slot=intake(add("W","legendary"))
              if n==1 then assert(effect=="replace"and slot==oldSlot)else assert(effect=="upgrade")end
              assert(T.mark(lead,"earthquake")==n and T.mark(lead,"relentless")==0)
              assert(F.trained(lead,true)==(n==5))
              -- A partially restored roster can take an earlier goal branch.
              -- It must not put Relentless back on the recruiter.
              if n==1 then
                 local saved=eclipse.imprints[1]
                 eclipse.imprints[1]=mark("poison")
                 assert(not F.roster(v).complete)
                 assert(intake(add("D","normal"))=="convert")
                 eclipse.imprints[1]=saved
              end
              assert(intake(add("D","normal"))=="convert")
              assert(T.mark(lead,"earthquake")==n and T.mark(lead,"relentless")==0)
           end
           assert(intake(add("W","legendary"))=="convert")
           assert(F.supply(v,F.roster(v)).task=="bash")
        end
        """)

    def test_bash_replaces_only_volley_and_finishes_both_slot_budgets(self):
        self.vm.execute("""
        for _,heavy in ipairs({false,true})do
           local soul,eclipse,partner=specialists(heavy)
           lead.imprints[5]=mark("earthquake")
           for i=4,heavy and 5 or 6 do
              local host=v.units[i]
              for n=1,5 do
                 local d=add("W","advanced")
                 local t=F.roster(v)
                 local plan=F.supply(v,t)
                 assert(plan.task=="bash"and plan.target=="W"and plan.donor==d.id)
                 assert(t.bash==host and t.keep[host.id]=="support"and t.complete)
                 local a=F.absorb(v,t,d.id,false)
                 assert(a.receiver==host.id and a.victim==d.id and d.signature=="bash")
                 local op,slot=F.imprint(host,d,a.imprints,v.context)
                 if n==1 then assert(op=="replace"and host.imprints[slot].id=="volley")
                 else assert(not op and not slot)end
                 local after=T.apply(host,d,op,slot)
                 host.level,host.imprints=after.level,after.imprints
                 assert(F.trained(host)and T.mark(host,"bash")==n and T.mark(host,"volley")==0)
                 assert(T.mark(host,"transfer")==5 and T.mark(host,"blind")==5)
                 assert(T.mark(host,"earthquake")==5 and T.mark(host,"relentless")==5)
                 assert(table.remove(v.units)==d)
                 v.used=v.used-T.cost(d)
              end
           end
           local plan=F.supply(v,F.roster(v))
           assert(plan.task=="support"and plan.target=="A"and not F.roster(v).bash)
           assert(T.mark(eclipse,"volley")==5 and F.trained(partner))
           -- Every surplus signature must preserve the final hands, even
           -- when another Normal M would force Transfer on the lead to 5.
           for key,root in pairs(E.book.families)do
              local form=E.book.forms[root]
              local d=add(form.symbol,form.grade)
              local t=F.roster(v)
              local a=F.absorb(v,t,nil,true)
              assert(a.victim==d.id and t.keep[lead.id]and t.keep[phantom.id],key)
              local host=d.signature=="transfer"and phantom or lead
              assert(a.receiver==host.id,key)
              local op,slot=F.imprint(host,d,a.imprints,v.context)
              local out,effect=T.apply(host,d,op,slot)
              assert(effect.kind=="convert"and out.level>host.level,key)
              assert(table.remove(v.units)==d)
              v.used=v.used-T.cost(d)
           end
           assert(T.mark(soul,"soul_split")==5 and T.mark(phantom,"chain")==5)
        end
        """)

    def test_bash_uses_surplus_w_and_resumes_on_the_same_support(self):
        self.vm.execute("""
        local soul,eclipse,partner=specialists(false)
        local a,b=v.units[4],v.units[5]
        local cards={{sym="A",grade="prism"},{sym="W",grade="advanced"},{sym="W",grade="legendary"}}
        local donor=add("W","advanced")
        local t=F.roster(v)
        assert(t.task=="lead_quake"and F.omen(cards,v.units,t.task)==3)
        local intake=F.absorb(v,t,nil,true)
        assert(intake.receiver==a.id and intake.victim==donor.id)
        local op,slot=F.imprint(a,donor,intake.imprints,v.context)
        a.imprints=T.apply(a,donor,op,slot).imprints
        assert(table.remove(v.units)==donor)
        v.used=v.used-T.cost(donor)
        lead.imprints[5]=mark("earthquake")
        -- A resume can renumber the fighters and lose all four recruits.
        a.id,b.id=b.id,a.id
        a.imprints[1],a.imprints[4]=a.imprints[4],a.imprints[1]
        for i=12,9,-1 do assert(table.remove(v.units,i).follower)end
        t=F.roster(v)
        assert(t.task=="bash"and t.bash==a and t.keep[a.id]and t.keep[b.id])
        local pos,why=F.omen(cards,v.units,t.task)
        assert(pos==2 and why=="bash")
        cards[2].locked=true
        assert(F.omen(cards,v.units,t.task)==1)
        local volley=add("A","normal")
        assert(F.absorb(v,F.roster(v),volley.id,false).receiver==lead.id)
        -- Missing control on another support takes priority without undoing Bash.
        eclipse.imprints[1].level=4
        t=F.roster(v)
        assert(t.task=="earthquake"and not t.bash and t.keep[a.id])
        eclipse.imprints[1].level=5
        assert(F.roster(v).bash==a)
        soul.imprints[4]=mark("volley")
        a.id,soul.id=soul.id,a.id
        t=F.roster(v)
        assert(t.task=="soul_split"and t.split~=a and not t.bash)
        assert(t.keep[partner.id]and t.keep[eclipse.id]and t.keep[a.id])
        """)

    def test_wait_for_real_slot_budget_gear_and_an_unlocked_branch(self):
        self.vm.execute("""
        settled()
        local heavy=add("A","prism",nil,1,nil,2)
        assert(not F.roster(v).exchange)
        local nextOne=add("A","prism")
        local t=F.roster(v)
        assert(t.exchange and t.exchange.receiver==nextOne.id)
        local req={id=nextOne.id,branch=t.exchange.branch}
        local cards=cardsFor(nextOne)
        cards[2].locked=true
        assert(F.promotion(nextOne,cards,v.units,v.context,req)==1)
        cards[2].locked=false
        assert(F.promotion(heavy,cards,v.units,v.context,req)==1)
        assert(F.promotion(nextOne,{cards[2],cards[1]},v.units,v.context,req)==1)
        local function retained()
           local team=F.roster(v)
           assert(not team.exchange and team.keep[3]and not team.keep[nextOne.id])
        end
        v.context.wave=1000;retained()
        v.context.wave=1001;v.context.pressure=true;retained()
        v.context.pressure=false;v.context.boss=true;retained()
        v.context.boss=false;v.context.judgement=true;retained()
        v.context.judgement=false;v.context.gear["48"]=nil;retained()
        v.context.gear["48"]=1;v.units[3].locked=true;retained()
        v.units[3].locked=nil;v.units[9].leaves=1001;retained()
        v.units[9].leaves=nil;v.units[3].imprints[1].level=4;retained()
        v.units[3].imprints[1].level=5;nextOne.locked=true;retained()
        nextOne.locked=nil
        assert(F.roster(v).exchange)
        """)

    def test_rebuild_an_incomplete_line_without_consuming_a_trained_engineer(self):
        self.vm.execute("""
        settled()
        local eclipse=v.units[3]
        eclipse.owner="A10"
        local engineer=v.units[4]
        engineer.owner,engineer.symbol,engineer.grade="D04","D","advanced"
        engineer.signature=nil
        engineer.signature=T.signature(engineer)
        engineer.imprints={mark("blind"),mark("earthquake")}
        local archer=table.remove(v.units,5)
        v.used=v.used-1
        local t=F.roster(v)
        assert(t.task=="seraph"and t.free==1 and not t.exchange)
        assert(t.keep[engineer.id]and t.keep[eclipse.id]and #t.archers==4)
        assert(not F.absorb(v,t,nil,true))
        local pending=add("A","prism")
        local rider=add("H","rare")
        t=F.roster(v)
        assert(t.keep[pending.id]and t.keep[engineer.id]and not t.exchange)
        assert(F.absorb(v,t,nil,false).victim==rider.id)
        pending.owner,pending.rank,pending.imprints="A09",3,archer.imprints
        t=F.roster(v)
        assert(not t.exchange and not t.keep[rider.id]and t.keep[engineer.id]and #t.archers==5)
        """)

    def test_mastery_and_galaxy_stones_cannot_evict_a_veteran(self):
        self.vm.execute("""
        -- W1372 produced a Mastery Stone Hussar with the second Engineer at EQ4.
        for _,stage in ipairs({{"A","prism","A10"},{"D","advanced","D04"},
                                 {"A","rare","A06"},{"H","rare","H06"}})do
           for _,rank in ipairs({2,3})do
              local heavy=stage[3]=="A06"
              settled(heavy)
              if stage[3]~="A10"then v.units[3].owner="A10"end
              if stage[1]=="H"then
                 local d=v.units[4]
                 d.owner,d.symbol,d.grade="D04","D","advanced"
                 d.signature=nil
                 d.signature=T.signature(d)
                 d.imprints={mark("blind"),mark("earthquake",4)}
              end
              local extra=add(stage[1],stage[2],stage[3],18)
              if rank==2 then
                 extra.rank,extra.level,extra.owner=2,8,nil
                 extra.form=E.book.forms[E.book.owners[stage[3]]].parent
              end
              local t=F.roster(v)
              assert(not t.exchange and not t.keep[extra.id])
              for i=1,heavy and 7 or 8 do assert(t.keep[i])end
              local a=F.absorb(v,t,nil,false)
              assert(a.victim==extra.id and t.keep[a.receiver])
              if rank==3 then
                 extra.imprints={mark("blind",1)}
                 t=F.roster(v)
                 assert(not t.keep[extra.id]and F.absorb(v,t,nil,true).victim==extra.id)
              end
           end
        end
        """)
