"""Check the native damage study's scope and the interpretation of HP deltas."""
import copy
import math
import unittest
from collections import Counter

from autobound.core.luajit import LIBRARY, LuaState
from autobound.core.records import digest
from autobound.studies import scaling as s
from autobound.workspace import source_file


def sample(name, atoms):
    maxhp, hp, attack = s.SETTINGS[name]
    entries = [dict(actor=who, n=value, tick=t, mult=1) for who, value, t in atoms]
    loss = sum(x["n"] for x in entries)
    return dict(owner="A09", helper="A01", kind="Goblin", skills=["celestial_return"], stage=0, choices={}, wave=1, seed=2417,
                ticks=540, randomCalls=3, multiplier=1, start=hp, final=hp-loss, maximum=maxhp, finalMax=maxhp,
                condition=name, atk=attack, casts={}, inputs=entries, hits=entries, defended=entries, hurts={},
                losses=[dict(tick=15, after=hp-loss, loss=loss)], params={}, basics={"owner": 1},
                peakEnemies=1, peakAllies=2)


class StudySchedule(unittest.TestCase):
    def test_stages_follow_the_first_choice_across_two_new_picks(self):
        _, data = s.scaling_index.tables()
        stages, gates = {}, []
        for key, owner in data["awakening_owners"].items():
            stages[key] = {}
            for first in owner["candidates"]:
                config = data["awakenings"][first]
                other = [k for k in owner["candidates"] if k != first]
                params = config.get("params", {})
                arrays = [v for v in params.values() if isinstance(v, list)]
                values = config.get("values", arrays[0] if len(arrays) == 1 else [None]*3)
                stages[key][first] = [
                    dict(added=k, stage=i+1, level=i+1, value=values[i],
                         params={p: v[i] if isinstance(v, list) else v for p, v in params.items()})
                    for i, k in enumerate([first, *other[:2]])
                ]
        for level in (1, 28, 29, 30, 31, 59, 60, 61, 99, 100, 101, 150, 200, 300):
            count = sum(level >= x for x in (30, 60, 100))
            for stage in range(count+1):
                pending = stage < count
                gates.append(dict(level=level, stage=stage, pending=pending, started=not pending,
                                  mode="spin" if pending else "battle",
                                  **({"next": "W09"} if pending else {"actor": {}})))
        rows, audit = s.stage_table(stages, gates)
        self.assertEqual(audit["failed"], 0)
        self.assertEqual(sum(r["owner_count"] for r in rows), 2097)
        self.assertEqual([r["min_level"] for r in rows if r["effect"] == "A01"], [30, 60, 100])
        self.assertEqual(len(rows), 531)
        stages["W09"]["W28"][2]["added"] = "W28"
        with self.assertRaisesRegex(ValueError, "Invalid awakening"):
            s.stage_table(stages, gates)

    def test_every_prism_pair_and_both_exclusive_choices(self):
        book, data = s.scaling_index.tables()
        owners = s.scaling_index.prism_classes(book, data)
        planned = list(s.plans())
        self.assertEqual(len(planned), 60)
        self.assertEqual({(o, k) for o, _, keys in planned for k in keys},
                         {(x["owner"], k) for x in owners for k in x["choices"].split()})
        for x in owners:
            hands = [keys for o, _, keys in planned if o == x["owner"]]
            self.assertEqual(hands[0], ())
            self.assertTrue(all(len(set(keys)) == 3 for keys in hands[1:]))
            self.assertTrue(any(set(x["exclusive"].split()) <= set(keys) for keys in hands))

    def test_secondary_classes_cover_all_skills_and_awakening_ids(self):
        book, data = s.scaling_index.tables()
        plans = list(s.class_plans(book, data))
        self.assertEqual({k for _, _, _, keys, _ in plans for k in keys}, data["awakenings"].keys())
        self.assertEqual({k for _, _, _, _, row in plans for k in row["skills"]}, data["skills"].keys())
        self.assertEqual({who for group, who, _, _, _ in plans if group != "form"}, book["owners"].keys())
        for group, who, _, keys, _ in plans:
            if group == "form":
                self.assertFalse(keys)
                continue
            if group == "class":
                self.assertEqual(len(set(keys)), 3)
            self.assertTrue(set(keys) <= set(data["awakening_owners"][who]["candidates"]))

    @unittest.skipUnless(LIBRARY.is_file(), "Requires the matching Slotbound LuaJIT")
    def test_lua_contact_schedule_matches_independent_reader(self):
        # Run only the enumerators. The private trial, roster and choice
        # constructors never execute in this offline check.
        book, data = s.scaling_index.tables()
        marks = {book["forms"][k]["signature"]: True for k in book["families"].values()}
        choices = {k: " ".join(v.get("choices", ())) for k, v in s.schedule()}
        prelude = """
local input, run
local scalingReaders={stages=function()return {}end,gates=function()return {}end}
local A={pool=function(u)return u.candidates end}
local function awakenedUnit(u)return u end
local function module()return {units=input.units}end
local function copy(t)return {unpack(t)}end
local function sortedKeys(t)
   local list={}
   for k in pairs(t)do list[#list+1]=k end
   table.sort(list)
   return list
end
local function visitForms(visit)
   for code,x in pairs(input.forms)do visit(code,x.symbol,x.grade,x.rank,nil)end
end
local late={register=function(name,fn)assert(name=="scaling");run=fn end}
local function status()end
local love={event={pump=function()end}}
local function seeded(seed,probe,owner,picks,active)
   assert(seed==2417 and type(probe)=="function")
   if active==false then return ""end
   if type(owner)=="string"and type(picks)=="table"then return table.concat(picks," ")end
   return true
end
"""
        check = """
Scaling.picks=function()end
function checkSchedule(data)
   input=data
   local actual=run(data.marks).contacts
   for key,expected in pairs(data.schedule)do
      assert(actual[key],key)
      if type(actual[key])=="string"then assert(actual[key]==expected,key)end
      actual[key]=nil
   end
   assert(not next(actual),next(actual))
end
"""
        files = [source_file(k).read_text(encoding="utf8") for k in s.SOURCES if k.startswith("Scaling/")]
        with LuaState() as runtime:
            runtime.execute("\n".join([prelude, *files, check]))
            runtime.call("checkSchedule", dict(units=data["awakening_owners"], forms=book["forms"],
                                              marks=marks, schedule=choices))

    def test_fixed_contacts_exclude_player_and_campaign_clocks(self):
        meta = {k: digest(source_file(k)) for k in s.SOURCES}
        meta.update(study="scaling", build="27477013")
        cases = dict(s.schedule())
        self.assertEqual(s.config(meta), len(cases))
        self.assertEqual(Counter(k.split("/")[0] for k in cases),
                         {"card": 50, "route": 48, "soul": 32, "prism": 600, "mark": 149, "execute": 8,
                          "blast": 7, "return": 40, "limit": 60, "form": 378, "class": 336})
        for extra in ({"study": "expedition"}, {"spec": "test"}, {"clock": 3},
                      {"Tempo/99_tempo.lua": "active"}, {"Scaling/20_prism.lua": "changed"}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                s.config(meta | extra)
        with self.assertRaisesRegex(ValueError, "Incomplete schedule"):
            s.validate({"mark/poison/late": {}})


class Interpretation(unittest.TestCase):
    def test_keep_thresholds_separate_from_proportional_damage(self):
        arms = {name: sample(name, [("owner", atk * (1.3 if hp/maxhp < .3 else 1), 15),
                                    ("partner", 111, 15)]) for name, (maxhp, hp, atk) in s.SETTINGS.items()}
        result = s.hp_contrast(arms)
        self.assertEqual(result["raw_total"], 1000)
        self.assertEqual(result["both_hp_ratio"], 1)
        self.assertEqual(result["max_hp_ratio"], 1.3)
        self.assertEqual(result["attack_ratio"], 2)
        self.assertEqual(result["fraction_per_window"], 0)

    def test_detect_small_hp_component_on_top_of_a_flat_hit(self):
        arms = {name: sample(name, [("owner", 1000, 15), ("other", maxhp * .001, 15)])
                for name, (maxhp, hp, _) in s.SETTINGS.items()}
        # Keep printed totals positive even when a different arm has low current HP.
        self.assertAlmostEqual(s.hp_contrast(arms)["fraction_per_window"], .001)
        arms["both_hp"]["inputs"][0]["tick"] += 1
        self.assertIsNone(s.hp_contrast(arms)["fraction_per_window"])
        arms["both_hp"]["kind"] = "another"
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            s.hp_contrast(arms)

    def test_no_hit_does_not_estimate_the_hp_component(self):
        arms = {name: sample(name, []) for name in s.SETTINGS}
        row = s.hp_contrast(arms)
        self.assertEqual(row["inputs"], 0)
        self.assertIsNone(row["fraction_per_window"])

    def test_only_isolated_pulses_count_and_zeros_are_kept(self):
        r = sample("reference", [("other", 10, 10), ("owner", 1000, 15), ("other", 10, 15)])
        r.update(key="poison", time=416, wave=1500, entry={"kind": "test"}, scale=1.036**-1350,
                 maximum=1e25, start=1e25, final=1e25, losses={})
        summary = s.pulse_summary("trial", r)
        self.assertEqual((summary["inputs"], summary["isolated"], summary["lost_nothing"]), (2, 1, 1))
        self.assertEqual(summary["median_loss"], 0)
        r["inputs"] = []
        self.assertIsNone(s.pulse_summary("trial", r)["median_loss"])

    def test_damage_receipts_may_be_smaller_than_hp_resolution(self):
        r = sample("reference", [("owner", 1000, 15)])
        hp = float(2**70)
        self.assertGreater(math.ulp(hp), 1000)
        r.update(maximum=hp, start=hp, final=hp, finalMax=hp, losses={})
        s.validate_trace("rounding", r, {})
        row = s.contact("rounding", r)
        self.assertEqual((row["owner_hit_total"], row["hp_lost"]), (1000, 0))

    def test_no_skill_and_wrong_clock_are_never_negative_results(self):
        arms = {f"class/H01/1/{w}/{x}": dict(owner="H01", skills={}, casts={})
                for w in (1, 1000) for x in ("reference", "both_hp", "attack")}
        arms["blast/1000/4"] = dict(maximum=416, ownerHp=1e15)
        self.assertEqual(len(s.exclusions(arms, True)), 7)
        self.assertEqual(len(s.exclusions(arms, False)), 6)
        arms["class/H01/1/1000/attack"]["skills"] = ["crushing_slam"]
        with self.assertRaisesRegex(ValueError, "Mixed Heavy Cavalry"):
            s.exclusions(arms, True)

    def test_indirect_comparison_requires_a_single_input(self):
        r = sample("reference", [("owner", 140, 15), ("owner", 400, 16), ("partner", 100, 16)])
        r["losses"] = [dict(tick=15, loss=139), dict(tick=16, loss=500)]
        for a in r["inputs"][:2]:
            a.update(awakeningDamage=True, indirect=True)
        report = s.contact("card/archer/near/416", r)
        self.assertEqual(report["indirect_inputs"], 2)
        self.assertEqual(report["indirect_isolated"], 1)
        self.assertEqual(report["indirect_peak"], 400)
        self.assertEqual(report["indirect_peak_loss"], 139)

    def test_reject_incomplete_or_mismatched_contacts(self):
        r = sample("reference", [("owner", 1000, 15)])
        s.validate_trace("probe", r, {"choices": (), "wave": 1})
        for edit in (dict(seed=1), dict(ticks=0), dict(choices=["M33"]), dict(wave=2),
                     dict(losses={}), dict(final=0), dict(multiplier=2)):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                s.validate_trace("probe", r | edit, {"choices": (), "wave": 1})
        corrupt = copy.deepcopy(r)
        corrupt["inputs"][0]["tick"] = 541
        with self.assertRaisesRegex(ValueError, "Malformed"):
            s.validate_trace("probe", corrupt, {})
