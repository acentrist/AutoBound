"""All tested menu and Nudge decisions run with the game and RNG absent."""
import gzip
import itertools
import json
import os
import unittest
from collections import Counter
from fractions import Fraction
from pathlib import Path

from autobound.policy import menus, nudge
from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.workspace import OUTPUT, source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


class MenuCatalog(unittest.TestCase):
    def test_generation_and_mass(self):
        menus.check_menus()
        config, rows = menus.compile_menus(menus.sources())
        self.assertEqual(len(rows), 48 + 42 + 15 + 8)
        self.assertEqual(config["stones"]["10"]["rates"]["special"], 1500)
        for entry in config["stones"].values():
            self.assertEqual(sum(entry["rates"].values()), 10000)
        self.assertEqual(config["stones"]["04"]["draws"], 3)
        self.assertTrue(config["stones"]["04"]["pick"])
        self.assertEqual(config["stones"]["22"]["rank"], 3)
        self.assertEqual(config["weights"], dict(W=2000, A=2000, S=2000, M=1500, H=1500, D=1000))

    def test_named_priorities_match_reviewed_ids(self):
        config, _ = menus.compile_menus(menus.sources())
        self.assertEqual(config["offers"]["targets"], "26 15 07 04 12 22 19 27".split())
        self.assertEqual(config["offers"]["other"], "39 23 20 30 31 18 13 11 16 08 36".split())
        self.assertEqual(config["offers"]["items"], "48 51 02 15 32 01 44 14".split())
        self.assertEqual(config["spares"], "29 14 38 28 05 33 40 34 35 24 17 06 03 01 09 21 02 25 37 32".split())
        self.assertEqual(config["manual"], ["12", "04", "07", "26"])

    def test_equipment_export_keeps_engineer_bonuses_out_of_shop_prices(self):
        catalog = menus.sources()
        order = menus.compile_menus(catalog)[0]["offers"]["items"]
        rows = menus.equipment_levels(catalog["items_stage1"], order)
        self.assertEqual(Counter(row["action"] for row in rows),
                         {"buy": 8, "upgrade": 9, "skip": 74, "bonus": 42})
        self.assertEqual(sum(row["essence"] for row in rows if row["action"] in ("buy", "upgrade")), 80)
        for row in rows:
            item = catalog["items_stage1"][row["id"]]
            self.assertNotIn(".png}", row["effect"])
            if row["action"] == "bonus":
                self.assertEqual(row["level"], item["maxLevel"] + 1)
                self.assertEqual(row["essence"], "")
                self.assertEqual(row["engineers"], 2 if item["type"] == "BATTLE" else 3)
                self.assertEqual(json.loads(row["scaled_fields"]), item["gearLevel"])
            else:
                self.assertEqual(row["essence"], item["prices"][row["level"] - 1])
                self.assertEqual(row["engineers"], "")
                self.assertEqual(row["action"] == "skip", row["id"] not in order)
        self.assertEqual([json.loads(row["scaled_fields"])["hpRatio"] for row in rows if row["id"] == "51"],
                         [0.35, 0.5, 0.65])

    def test_changed_or_ambiguous_catalog_identities_stop_compilation(self):
        for group, code, key in (("cores", "26", "UnknownHammer"), ("stones", "17", "UnknownStone"),
                                 ("items_stage1", "51", "SturdyShield")):
            data = menus.sources()
            data[group][code]["key"] = key
            with self.subTest(group=group), self.assertRaises(ValueError):
                menus.compile_menus(data)

    def test_rejects_missing_mass(self):
        data = menus.sources()
        del data["stones"]["10"]["special"]
        with self.assertRaisesRegex(ValueError, "distribution for 10"):
            menus.compile_menus(data)

    def test_integrated_payout_crosses_reel(self):
        view = dict(target="W", grid="WDWWWWWSW", actions=nudge.moves(), last=True)
        self.assertEqual(nudge.line_mask(view["grid"]), 186)
        self.assertEqual(nudge.score(view, view["actions"][1])["lines"], 12000)
        self.assertEqual(nudge.decide(view)["col"], 1)
        self.assertEqual(nudge.decide(view)["lines"], 24000)
        self.assertEqual(nudge.decide(dict(view, grid="WASMDHASM"))["reason"], "empty")
        self.assertEqual(nudge.decide(dict(view, actions=[]))["reason"], "unavailable")
        self.assertEqual(nudge.decide(dict(view, grid="JWJWWJJWJ"))["reason"], "jackpot")

    def test_target_and_all_joker(self):
        view = dict(target="W", grid="WWWWWWAWW", candle=1, last=True)
        move = nudge.moves()[0]
        value = nudge.score(view, move)
        self.assertEqual(value["rank"][:2], [10000]*2)
        self.assertEqual(nudge.score(dict(view, grid="JJJJJJAJJ"), move)["rank"][:2], [0, 0])
        self.assertEqual(nudge.score(dict(view, target="D"), move)["rank"][:2], [0, 10000])

    def test_archive_delivery_receipts(self):
        control = OUTPUT / "stage1-27477013/expeditions/expedition-27477013-159ef7c7d772"
        results = nudge.compare(control)["counts"]
        self.assertEqual(results["recorded"], 1510)
        self.assertEqual(results["confirmed_lines"], 2970)
        self.assertEqual(results["repaid_lines"], 2083)
        self.assertEqual(results["repaid_positions"], 842)
        self.assertEqual(results["different_button"], 41)
        self.assertEqual(results["no_yield"], 73)

    def test_outgoing_preview_and_conflicts(self):
        view = dict(grid="WASMDHASM", target="W", candle=1, preview=dict(col=2, symbol="D"))
        down, up, right, reverse = nudge.moves(True)[:4]
        for action, expected in zip((down, up, right, reverse, dict(right, cycle=True)),
                                    ("candle", "nominal", "preview", "preview", "wrap")):
            self.assertEqual(nudge.score(view, action)["source"], expected)
        self.assertEqual(nudge.score(dict(view, pearl=True), down)["rank"][-1], 50)
        self.assertEqual(nudge.score(dict(view, pearl=True), dict(down, cycle=True))["rank"][-1], 0)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            nudge.decide(dict(view, actions=[down], preview=dict(col=1, symbol="D")))


@unittest.skipUnless(DLL.is_file(), "Use Slotbound's LuaJIT")
class Decisions(unittest.TestCase):
    def setUp(self):
        v = self.vm = self.enterContext(Lua(DLL))
        v.prepare()
        v.pivot()
        v.vanguard()
        v.priorities()
        v.endurance()
        for f in menus.MENU_FILES:
            v.execute(source_file(f).read_text(encoding="utf8"))
        v.execute("""
        M=Expedition.menus; F=Expedition.pilot; V=Expedition.vanguard
        function validateMenu(view)F.nudge(view)end
        function compare(o)
           local y=F.nudge(o.view)
           local e=o.expected
           assert(y.kind==e.kind and y.reason==e.reason,o.view.grid.." kind")
           if e.kind=="nudge"then
              for _,k in ipairs({"col","direction","cycle","source","lines"})do
                 assert(y[k]==e[k],o.view.grid.." "..k)
              end
              for i,n in ipairs(e.rank)do assert(y.rank[i]==n,o.view.grid.." rank "..i)end
           end
        end
        """)

    def test_complete_line_and_final_materials(self):
        self.vm.execute(Path(__file__).with_name("late_supply.lua").read_text(encoding="utf8"))

    def check(self, **view):
        wanted = nudge.decide(view)
        self.vm.call("compare", dict(view=view, expected=wanted))
        return wanted

    def test_full_imprint_hands(self):
        self.vm.execute("""
        local B,T=Expedition.book,Expedition.transfer
        local d={id=2,level=1,symbol="A",grade="advanced",rank=1,traits={},imprints={}}
        local a={id=1,level=110,symbol="A",grade="advanced",rank=3,owner="A03",traits={}}
        local before,after=V.context(29,{}),V.context(151,{})
        local function choose(x,y,c,order)
           a.imprints={x,y}
           local action,i=F.imprint(a,d,order or {"blind"},c)
           assert(action=="replace"and a.imprints[1]==x and a.imprints[2]==y)
           return a.imprints[i].id
        end
        local tests=0
        for k in pairs(B.imprints)do
           for j in pairs(B.imprints)do
              if k<j and k~="blind"and j~="blind"then
                 for l=1,5 do
                    local x,y={id=k,level=l},{id=j,level=6-l}
                    assert(choose(x,y,before)==choose(y,x,before))
                    assert(choose(x,y,after)==choose(y,x,after))
                    assert(choose(x,y,before,{"blind",k})==j)
                    tests=tests+1
                 end
              end
           end
        end
        assert(tests==496*5)
        local guard={id="brace",level=5}
        assert(choose(guard,{id="self_destruct",level=1},before)=="self_destruct")
        assert(choose(guard,{id="ruin",level=5},after)=="ruin")
        assert(choose(guard,{id="poison",level=5},after)=="poison")
        assert(F.imprint(a,d,{},before)=="convert")
        a.imprints={{id="blind",level=5},guard}
        assert(F.imprint(a,d,{"blind"},before)==nil)
        a.imprints={guard}
        assert(F.imprint(a,d,{},before)==nil)
        assert(not pcall(choose,guard,guard,before))
        assert(not pcall(choose,guard,{id="unseen",level=1},before))
        assert(not pcall(choose,guard,{id="pierce",level=6},before))
        """)

    def test_ban_stamp_masks_and_profile(self):
        self.vm.execute("""
        local C=Expedition.choices
        local function ban(plan,units,board)
           local order,ready=F.stamp(plan.ban,units)
           local nextPlan={target=plan.target,bet=plan.bet,ban=order}
           local v={price=100,gold=550,credit=false,n=1,left=6,grid=board}
           local eligible=C.arm(v,nextPlan).ban
           return eligible[1],ready
        end
        function verifyStamp(x)
           local symbol,ready=ban(x.plan,x.units,x.grid)
           assert(symbol==x.expected and ready==x.ready,"Ban Stamp mismatch: "..x.grid)
        end
        """)
        order = list("SWMHAD")
        weights = dict(W=20, A=20, S=20, M=15, H=15, D=10)
        line = [dict(owner="A09")] + [dict(symbol="A", grade="advanced", imprints=[dict(id="blind", level=5)])]*5
        extra = [dict(symbol="A", grade="rare", imprints=[])]
        for roster, ready in [(line[1:], False), (line[:-1], False), (line+extra, False), (line, True)]:
            for target in weights:
                for mask in range(64):
                    grid = "".join(k for i, k in enumerate(order) if mask & (1 << i)).ljust(9, "J")
                    legal = [k for k in order if k in grid and k != target]
                    winner = max(legal, key=weights.get) if ready and legal else next(iter(legal), None)
                    obj = dict(plan=dict(ban=order, target=target, bet=1), units=roster, grid=grid, ready=ready)
                    if winner:
                        obj["expected"] = winner
                    self.vm.call("verifyStamp", obj)
        sample = OUTPUT / "stage1-27477013/experiments/practice-27477013-abf136dc33c5/raw/mods/practice.jsonl.gz"
        requests = {}
        seen = Counter()
        with gzip.open(sample, "rt", encoding="utf8") as stream:
            for line in stream:
                e = json.loads(line)
                d = e["data"]
                if e["kind"] == "plan":
                    units = d["input"]["units"]
                if d.get("kind") != "spin":
                    continue
                if e["kind"] == "request":
                    requests[d["id"]] = d["proposal"]
                elif e["kind"] == "accepted":
                    req = requests.pop(d["id"])
                    old = d["receipt"]["armed"].get("ban")
                    if not old:
                        continue
                    archers = [u for u in units if u.get("symbol") == "A" and u["grade"] in ("rare", "advanced")]
                    full = [any(m["id"] == "blind" and m["level"] == 5 for m in u["imprints"]) for u in archers]
                    ready = len(full) >= 5 and all(full) and any(u.get("owner") == "A09" for u in units)
                    grid = req["input"]["grid"]
                    valid = [k for k in req["plan"]["ban"] if k in grid and k != req["plan"]["target"]]
                    self.assertEqual(old, valid[0])
                    highest = max(valid, key=weights.get)
                    pick = highest if ready else old
                    self.vm.call("verifyStamp", dict(plan=req["plan"], units=units, grid=grid, ready=ready,
                                                     expected=pick))
                    seen["uses"] += 1
                    seen["possible"] += old != highest
                    seen["change"] += old != pick
        self.assertEqual(seen, dict(uses=107, possible=17, change=8))

    def test_all_single_blocker_masks(self):
        # Whole-grid checks are independent of the full measurement fixture.
        count = 0
        for target in nudge.ORDINARY:
            other = "A" if target == "W" else "W"
            for col in (1, 2, 3):
                for direction in (1, -1):
                    i = col - 1 + (6 if direction == 1 else 0)
                    move = dict(col=col, direction=direction, cycle=False)
                    for mask in range(256):
                        row = "".join("J" if mask & 1 << j else target for j in range(8))
                        grid = row[:i] + other + row[i:]
                        self.check(grid=grid, target=target, last=True, actions=[move],
                                   preview=dict(col=col, symbol=target))
                        count += 1
        self.assertEqual(count, 9216)

    def test_spin_budget(self):
        self.vm.execute("function verifyCost(x) assert(F.price(x)==x.expected) end")
        checked = 0
        prices = (0, 25, 49, 50, 75, 99, 100, 101, 150, 199, 200, 250, 300, 350)
        for base, left, last in itertools.product(prices, (1, 4), (0, 50)):
            for leaf, rewind, nudge_due, credit, waived in itertools.product([False, True], repeat=5):
                cut = 25*rewind + 50*nudge_due + last*(left == 1)
                expected = 0 if credit or waived else max(0, base//(1+leaf) - cut)
                self.vm.call("verifyCost", dict(base=base, left=left, last=last, leaf=leaf, rewind=rewind,
                                               nudge=nudge_due, credits=int(credit), waived=waived,
                                               expected=expected))
                checked += 1
        self.assertEqual(checked, 1792)

    def test_manual_eligibility_and_receipts(self):
        self.vm.execute("""
        function manualCheck(x)
           local result=F.manual(x.view,x.plan,x.ready,x.view.pendingSeal)
           assert(#result==#x.expected,"Wrong action count")
           for i,a in ipairs(result)do
              assert(a.id==x.expected[i][1]and a.target==x.expected[i][2],"Wrong manual action")
           end
        end
        """)
        keys = ["12", "04", "07", "26"]
        base = dict(credit=False, left=3, price=100, grid="WJAMMSSDW")
        plan = dict(target="W", bet=2, ban=list("SWMHAD"))
        cases = 0
        for flags in itertools.product((False, True), repeat=4):
            ready = dict(zip(keys, flags))
            for n, gold, seal in itertools.product((1, 2, 3), (99, 100, 299, 300), ("W", "D")):
                view = dict(base, n=n, gold=gold, pendingSeal=seal)
                actions = ("W", "S" if n >= 2 else None, n == 2 and gold >= 300 and (flags[3] or seal == "W"),
                           n == 2)
                expected = [[k, v] for k, v in zip(keys, actions) if v and ready[k] and gold >= 100]
                self.vm.call("manualCheck", dict(view=view, plan=plan, ready=ready, expected=expected))
                cases += 1
        self.assertEqual(cases, 384)
        sample = OUTPUT / "stage1-27477013/experiments/practice-27477013-abf136dc33c5/raw/mods/practice.jsonl.gz"
        held, used = set(), set()
        counts = Counter()
        with gzip.open(sample, "rt", encoding="utf8") as stream:
            for line in stream:
                event = json.loads(line)
                data = event["data"]
                action = data.get("kind")
                if event["kind"] == "request" and action == "spin":
                    before = data["proposal"]
                if event["kind"] != "accepted":
                    continue
                receipt = data["receipt"]
                if action.startswith("core_") and "held" in receipt:
                    held = set(receipt["held"])
                if action == "battle":
                    used.clear()
                if action != "spin":
                    continue
                plan, view = before["plan"], before["input"]
                ready = {k: k in held and k not in used for k in keys}
                self.assertEqual(ready["26"], view["usableHammer"])
                got = receipt["armed"]
                actions = (plan["target"] if got.get("crown") else None, got.get("ban"),
                           got.get("double"), got.get("hammer"))
                expected = [[k, v] for k, v in zip(keys, actions) if v]
                self.vm.call("manualCheck", dict(view=view, plan=plan, ready=ready, expected=expected))
                used.update(k for k, _ in expected if k in ("04", "26"))
                counts.update(k for k, _ in expected)
                counts.update(spins=1)
        self.assertEqual(counts, {"spins": 457, "12": 394, "04": 107, "26": 134, "07": 134})

    def test_omen_orders_and_material_shortages(self):
        self.vm.execute("""
        local B=Expedition.book
        local pool={}
        for k,v in pairs(B.families)do
           local f=B.forms[v]
           pool[#pool+1]={sym=f.symbol,grade=f.grade}
        end
        local w={owner="W09",symbol="W",grade="prism",level=763,imprints={}}
        local a={owner="A09",symbol="A",grade="prism",level=1697,imprints={{id="overlord",level=1}}}
        local line={w,a}
        for i=1,5 do
           line[#line+1]={symbol="A",grade="advanced",imprints={{id="blind",level=i<=2 and 5 or 4}}}
        end
        local checked=0
        for _,team in ipairs({{},{w},{w,a},line})do
           local function pick(x,y,z)
              local cards={pool[x],pool[y],pool[z]}
              checked=checked+1
              return cards[F.omen(cards,team)]
           end
           for i=1,#pool-2 do
              for j=i+1,#pool-1 do
                 for k=j+1,#pool do
                    local p=pick(i,j,k)
                    assert(p==pick(j,k,i)and p==pick(k,i,j)and p==pick(k,j,i)
                        and p==pick(i,k,j)and p==pick(j,i,k),"Order-sensitive Omen")
                 end
              end
           end
        end
        assert(checked==107880)
        local x,y,z={sym="M",grade="normal"},{sym="A",grade="advanced"},{sym="S",grade="rare"}
        local pos,reason=F.omen({x,y,z},line)
        assert(pos==2 and reason=="blind")
        assert(F.omen({x,y,z},{})==3)
        for i=3,7 do line[i].imprints[1].level=5 end
        assert(F.omen({x,y,z},line)==1)
        a.imprints[2]={id="transfer",level=4}
        assert(F.omen({x,y,z},line)==3)
        y.locked=true
        local d={sym="D",grade="prism"}
        local h={sym="W",grade="prism"}
        assert(F.omen({h,y,d},line)==3)
        line[8]={symbol="D",grade="prism"};line[9]={symbol="D",grade="prism"}
        assert(F.omen({h,y,d},line)==1)
        h.locked=true;d.locked=true
        assert(not pcall(F.omen,{d,h,y},line))
        assert(not pcall(F.omen,{{sym="S",grade="new"}},line))
        assert(not pcall(F.omen,{{sym="S",grade="rare",trait="33"}},line))
        for i=1,32 do
           for j=1,32 do
              local p={sym="A",grade="rare",trait=("%02d"):format(i)}
              local q={sym="A",grade="rare",trait=("%02d"):format(j)}
              if i~=j then assert(F.omen({p,q},line)~=F.omen({q,p},line))end
              if i==14 then assert(F.omen({p,q},line)==1)end
           end
        end
        """)

    def test_invariant_under_button_order(self):
        for grid in ("WWAAMWHDW", "WDWWWWWSW", "WJWAWJHJM", "WWJJJAWWJ", "HHHJHHHHD", "JDHASMWWA"):
            for target in nudge.ORDINARY:
                for flags in ({}, dict(candle=2), dict(preview=dict(col=1, symbol="J"), battery=True),
                              dict(last=True, pearl=True), dict(crest=True)):
                    actions = nudge.moves(True) + nudge.moves(True, True)
                    v = dict(grid=grid, target=target, **flags)
                    a = self.check(actions=actions, **v)
                    b = self.check(actions=actions[::-1], **v)
                    self.assertEqual(a, b)

    def test_reject_unknown_and_duplicate_input(self):
        base = dict(grid="WASMDHASM", target="W", actions=nudge.moves())
        for extra in (dict(target="J"), dict(grid="A"), dict(actions=nudge.moves()*2),
                      dict(candle=1, preview=dict(col=1, symbol="D")), dict(paid=256), dict(candle=4),
                      dict(last=0), dict(actions=[dict(col=1, direction=0, cycle=False)])):
            with self.assertRaises(ValueError):
                nudge.decide(dict(base, **extra))
            with self.assertRaises(ValueError):
                self.vm.call("validateMenu", dict(base, **extra))

    def test_active_profile_offers(self):
        self.vm.execute("""
        function checkAction(e)
           local p=e.proposal
           if e.kind=="door"then
              local i,complete=F.door(p.cards,e.wave-1,{},e.held)
              local same=p.cards[i].reward==p.cards[p.pos].reward
              assert(same or complete and p.cards[p.pos].reward=="core")
              return same and "true"or "false"
           end
           local a
           if e.kind:match("^core_")then a=F.core(p.input)
           else
              local b={}
              for _,u in ipairs(p.field.units)do if u.form then b[u.id]=u.form end end
              local ctx=V.context(p.field.wave,p.field.gear,p.field.pressure,b)
              p.input.held=e.held
              a=F.shop(p.input,p.field.units,ctx)
              local budget,complete=F.shopBudget(p.input.essence,e.held)
              if a.kind=="buy"then
                 assert(p.input.cards[a.pos].cost<=budget)
                 assert(M.items[a.id].action=="reserve slot")
              elseif a.kind=="reroll"then
                 assert(complete or p.input.free)
              end
           end
           for _,k in ipairs({"kind","id","pos","discard"})do
              if a[k]~=p.action[k]then
                 if e.kind:match("^core_")then
                    assert(a.kind=="skip"and p.action.kind=="reroll"and #p.input.held==8)
                    for _,id in ipairs(p.input.held)do assert(M.cores[id]=="target")end
                 end
                 return "false"
              end
           end
           return "true"
        end
        """)
        results = Counter()
        saved, windows = 0, set()
        held = []
        alternatives = Counter()
        folder = OUTPUT / "stage1-27477013/experiments/practice-27477013-abf136dc33c5"
        with gzip.open(folder / "raw/mods/practice.jsonl.gz", "rt", encoding="utf8") as stream:
            for line in stream:
                event = json.loads(line)
                x = event["data"]
                if event["kind"] == "accepted" and x["kind"] in ("core_select", "core_skip"):
                    held = x["receipt"]["held"]
                if event["kind"] == "request" and x["kind"] in (
                    "core_select", "core_skip", "core_defer", "core_reroll", "shop_buy", "shop_reroll", "door"
                ):
                    x["held"] = held
                    if x["kind"] == "door":
                        # Old journal did not save the full door context. Check early rewards only.
                        if x["wave"] > 150:
                            continue
                    same = self.vm.read_json("checkAction", x)
                    results[x["kind"].split("_")[0], same] += 1
                    if not same and x["kind"] == "door":
                        options = {k["reward"] for k in x["proposal"]["cards"]}
                        alternatives["gold" if "gold" in options else "essence"] += 1
                    if not same and x["kind"] == "core_reroll":
                        saved += x["proposal"]["input"]["price"]
                        windows.add(x["wave"])
        self.assertEqual((saved, len(windows)), (280, 21))
        self.assertEqual(results, {("core", True): 54, ("core", False): 112,
                                   ("shop", False): 153,
                                   ("door", True): 3, ("door", False): 8})
        self.assertEqual(alternatives, {"gold": 6, "essence": 2})

    def test_all_possible_first_core_hands(self):
        # Contract is already held. All ordinary three-card subsets and permutations.
        accepted = [k for k, kind in menus.compile_menus(menus.sources())[0]["cores"].items()
                    if kind not in {"other machine", "starting contract"}]
        self.assertEqual(len(accepted), 39)
        self.vm.execute("""
        function hands(data)
           local v={held={"10"},order=1,attempt=1,price=0,spent=0,essence=2,free=2}
           for _,hand in ipairs(data)do
              local a,b,c,w=unpack(hand)
              for _,t in ipairs({{a,b,c},{a,c,b},{b,a,c},{b,c,a},{c,a,b},{c,b,a}})do
                 v.cards=t
                 local k=F.core(v)
                 if w==""then assert(k.kind=="skip")
                 else assert(k.kind=="select"and k.id==w and t[k.pos]==w)end
              end
           end
        end
        """)
        choices = menus.TARGETS + menus.RESERVES
        self.vm.call("hands", [[*t, next((c for c in choices if c in t), "")]
                               for t in itertools.combinations(accepted, 3)])

    def test_core_budget_and_replacement(self):
        self.vm.execute("""
        local v={held={"10"},cards={"01","15","02"},order=2,attempt=1,price=0,spent=0,essence=2,free=2}
        assert(F.core(v).kind=="reroll")
        v.price,v.spent,v.essence=2,11,25
        assert(F.core(v).id=="15")
        v.held={"18","26","30","16","20","23","27","19"}
        assert(F.core(v).discard=="16"and v.held[1]=="18"and v.held[8]=="19")
        v.cards={"01","02","03"};v.price=30
        assert(F.core(v).kind=="skip")
        v.cards[1]="41"
        assert(not pcall(F.core,v))
        v.held=M.offers.targets;v.cards={"01","02","03"};v.price=0;v.free=1;v.spent=0
        assert(F.core(v).kind=="skip")
        """)

    def test_all_item_levels_and_core_subsets(self):
        catalog = menus.sources()["items_stage1"]
        self.vm.execute("""
        function checkPurchases(all)
           local roster={}
           local function add(owner,list)
              roster[#roster+1]={symbol="A",grade="prism",owner=owner,imprints=list,level=30}
           end
           add("A09",{{id="overlord",level=3}})
           for i=1,4 do
              add("A09",{{id="blind",level=1},{id="earthquake",level=1}})
              roster[#roster+1]={follower=true}
           end
           local target={}
           for _,id in ipairs(M.offers.items)do target[id]=true end
           local c=V.context(151,{})
           local hand={step=2,price=1,free=false,held=M.offers.targets}
           local n=0
           for id,prices in pairs(all)do
              for lv,cost in ipairs(prices)do
                 n=n+1
                 c.gear={[id]=lv>1 and lv-1 or nil}
                 local card={id=id,level=lv-1,cost=cost,available=true}
                 hand.cards={card}
                 hand.essence=cost-1
                 assert(F.shop(hand,roster,c).kind=="leave")
                 hand.essence=cost
                 local choice=F.shop(hand,roster,c)
                 if target[id]then
                    assert(choice.kind=="buy"and choice.id==id and choice.pos==1,id)
                 else assert(choice.kind=="leave",id)end
                 card.available=false
                 assert(F.shop(hand,roster,c).kind=="leave")
              end
           end
           assert(n==91)
           -- A contract or a reserve can fill the eighth slot without completing the build.
           c.gear={}
           local v={step=1,price=1,free=false,cards={{id="11",available=true,cost=1}}}
           for mask=0,255 do
              v.held={}
              for i,id in ipairs(M.offers.targets)do
                 if math.floor(mask/2^(i-1))%2==1 then table.insert(v.held,id)end
              end
              if #v.held==7 then table.insert(v.held,"10")end
              v.essence=100
              assert(F.shop(v,roster,c).kind==(mask==255 and "reroll"or"leave"))
              for amount=0,26 do
                 local budget,ready=F.shopBudget(amount,v.held)
                 assert(ready==(mask==255))
                 assert(budget==(ready and amount or math.max(0,amount-12)))
              end
           end
        end
        """)
        self.vm.call("checkPurchases", {k: v["prices"] for k, v in catalog.items()})

    def test_shop_redraw_and_purchase_thresholds(self):
        self.vm.execute("""
        local c=V.context(21,{})
        local v={held={"10","26"},price=1,free=false,step=1,essence=100,
                 cards={{id="11",available=true,cost=1}}}
        assert(F.shop(v,{},c).kind=="leave")
        v.free=true
        assert(F.shop(v,{},c).kind=="reroll")
        v.essence=12
        assert(F.shop(v,{},c).kind=="leave")
        v.free=false
        v.cards[2]={id="02",cost=3,available=true}
        v.essence=14
        assert(F.shop(v,{},c).kind=="leave")
        v.cards[3]={id="02",cost=2,available=true}
        assert(F.shop(v,{},c).pos==3)
        v.cards[2].cost=2
        assert(F.shop(v,{},c).pos==2)
        v.held=M.offers.targets
        v.cards[2],v.cards[3]=nil,nil
        v.price=2
        v.essence=11
        assert(F.shop(v,{},c).kind=="leave")
        v.essence=12
        assert(F.shop(v,{},c).kind=="reroll")
        v.step=2
        assert(F.shop(v,{},c).kind=="leave")
        v.step=1
        v.price=3
        assert(F.shop(v,{},c).kind=="leave")
        v.held={"26","26"}
        assert(not pcall(F.shop,v,{},c))
        """)

    def test_all_gear_pairs_with_capacity(self):
        self.vm.execute("""
        local v={cards={},step=1,held=M.offers.targets,price=2,essence=25,free=false}
        local c=V.context(151,{})
        local function pick(x,y)
           v.cards={{id=x,available=true,cost=2},{id=y,available=true,cost=2}}
           local a=F.shop(v,{},c)
           if a.kind=="buy"then
              assert(v.cards[a.pos].id==a.id and M.items[a.id].action~="skip")
              return a.id
           end
           return a.kind
        end
        for x in pairs(M.items)do
           for y in pairs(M.items)do assert(pick(x,y)==pick(y,x))end
        end
        c.gear={["01"]=3,["02"]=3,["03"]=3,["06"]=3,["07"]=3,["32"]=3,["51"]=2}
        assert(pick("44","11")=="leave")
        c.gear["48"]=1
        assert(pick("44","48")=="leave")
        c.gear["02"]=1
        assert(pick("02","44")=="02")
        v.essence=1
        assert(pick("02","44")=="leave")
        v.cards={{id="02",available=true,cost=1,level=0}}
        assert(not pcall(F.shop,v,{},c))
        """)

    def test_late_door_worst_case(self):
        """Compare every distinct two- and three-way tradeoff with the pure Lua decision."""
        self.vm.execute("""
        function weighDoors(cases)
           local units={{owner="A09",imprints={{id="overlord",level=3}}}}
           for i=1,4 do
              units[#units+1]={follower=true}
              units[#units+1]={symbol="A",grade="advanced",imprints={{id="blind",level=1},{id="earthquake",level=1}}}
           end
           for _,case in ipairs(cases)do
              for _,held in ipairs({{},M.offers.targets})do
                 local idx,complete,late=F.door(case.cards,150,units,held)
                 assert(late and complete==(#held==8) and idx==case.best)
              end
           end
        end
        """)
        hosts = menus.sources()["hosts"]
        factors = {}
        for body, gear in itertools.product(hosts, repeat=2):
            stats = tuple(1 + sum(Fraction(str(hosts[k]["parameters"].get(stat, 0)))
                                  for k in {body, gear}) for stat in ("hp", "atk"))
            factors[stats] = dict(body=body, gear=gear)
        self.assertEqual(len(factors), 29)
        hands = []
        tradeoffs, worst = 0, 0
        for size in (2, 3):
            for offer in itertools.combinations(sorted(factors), size):
                # Ratios of two costs have constant derivative sign over 0 <= f <= 1.
                # The largest relative loss to any alternative is at an endpoint.
                low = min(a for h, a in offer)
                inert = [h for h, a in offer]
                fresh = [h/a for h, a in offer]
                costs = [h/(low+a) for h, a in offer]
                loss = [max(h/min(inert), r/min(fresh))-1 for h, r in zip(inert, fresh)]
                best = costs.index(min(costs))
                self.assertEqual(costs.count(costs[best]), 1)
                self.assertEqual(loss[best], min(loss))
                tradeoffs += min(loss) > 0
                worst = max(worst, loss[best])
                cards = [dict(factors[p], reward=r) for p, r in zip(offer, ("core", "gold", "essence"))]
                if size == 2:
                    cards.append(dict(body="blood", gear="sand", reward="fate"))
                hands.append(dict(cards=cards, best=best+1))
        self.assertEqual((len(hands), tradeoffs, worst), (4060, 527, Fraction(1, 20)))
        for i in range(0, len(hands), 100):
            self.vm.call("weighDoors", hands[i:i+100])

    def test_training_goals_resolve_to_known_families_and_marks(self):
        self.vm.execute("""
        local B=Expedition.book
        local signatures={lead_quake="earthquake",soul_split="soul_split",bash="bash"}
        for task,goal in pairs(F.objectives)do
           local symbol,name=F.target(task)
           assert(symbol==goal.symbol and name==task,task)
           local family=symbol.."/"..goal.grade
           local form=assert(B.forms[B.families[family]],task)
           if goal.owner then assert(B.forms[B.owners[goal.owner]].family==family,task)end
           if signatures[task] then
              assert(form.signature==signatures[task],task)
              local pos,reason=F.omen({{sym="A",grade="prism"},{sym=symbol,grade=goal.grade}},{},task)
              assert(pos==2 and reason==task,task)
              signatures[task]=nil
           else
              assert(not goal.preferOmen,task)
           end
        end
        assert(not next(signatures))
        assert(F.objectives.aura.symbol=="W" and F.objectives.aura.grade=="legendary")
        for _,goals in ipairs({F.controlLevels,F.recruitLevels})do
           for mark,level in pairs(goals)do assert(B.imprints[mark][level],mark)end
        end
        assert(not pcall(F.target,"unknown"))
        assert(not pcall(F.stone,{},"unknown"))
        """)

    def test_stone_ties_use_quality_then_rank_then_id(self):
        self.vm.execute("""
        local function stone(draws,rare,prism,rank)
           return {draws=draws,rank=rank,rates={
              normal=100-rare-prism,advanced=0,rare=rare,legendary=0,prism=prism}}
        end
        M.stones={
           a=stone(1,19,81,5), b=stone(2,10,0,5), c=stone(1,20,1,1),
           d=stone(1,20,1,2), e=stone(1,20,1,2),
        }
        local function pick(x,y)
           local cards={{id=x,ready=true},{id=y,ready=true}}
           return cards[F.stone(cards,"execute")].id
        end
        for _,pair in ipairs({{"b","a"},{"c","b"},{"d","c"},{"d","e"}})do
           local first,second=pair[1],pair[2]
           assert(pick(first,second)==first and pick(second,first)==first)
        end
        assert(F.stone({{id="d",ready=false}},"execute")==nil)
        """)

    def test_stones_and_all_host_pairs(self):
        self.vm.execute("""
        for x in pairs(M.stones)do
           for y in pairs(M.stones)do
              if x~=y then
                 local a,b={id=x,ready=true},{id=y,ready=true}
                 for task in pairs(F.objectives)do
                    assert(F.stone({a,b},task)~=F.stone({b,a},task))
                    assert(F.stone({a,{id=y,ready=false}},task)==1)
                 end
              end
           end
        end
        local x,y={id="15",ready=true},{id="21",ready=true}
        assert(F.stone({x,y},"archers")==1 and F.stone({x,y},"seraph")==2)
        assert(F.stone({x,y},"bash")==1)
        local units={{owner="A09",imprints={{id="overlord",level=3}}}}
        for i=1,4 do
           units[#units+1]={follower=true}
           units[#units+1]={symbol="A",grade="advanced",imprints={{id="blind",level=1},{id="earthquake",level=1}}}
        end
        local cards={}
        for a in pairs(M.hosts)do for b in pairs(M.hosts)do
           cards[#cards+1]={body=a,gear=b,reward="gold"}
        end end
        for i,x in ipairs(cards)do for j,y in ipairs(cards)do
           if i<j then
              for _,wave in ipairs({149,150})do
                 assert(F.door({x,y},wave,units)~=F.door({y,x},wave,units))
              end
           end
        end end
        local a,b,d={body="frost",gear="royal",reward="core"},{body="sand",gear="blood",reward="gold"},
            {body="sand",gear="blood",reward="fate"}
        assert(F.door({a,b,d},150,{})==1 and F.door({a,b,d},150,units)==2)
        local held=M.offers.targets
        assert(F.door({a,b,d},140,{},held)==2 and F.door({b,a,d},140,{},held)==1)
        a.body="sand";a.gear="blood";b.body="frost";b.gear="royal"
        assert(F.door({a,b,d},150,units,held)==1)
        assert(not pcall(F.door,{a},140,{},{"26","26"}))
        assert(not pcall(F.door,{d},150,units))
        """)
