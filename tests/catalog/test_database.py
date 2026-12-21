"""SQLite export must reconcile with the hash-checked catalog and measurement stream."""
import os
import shutil
import sqlite3
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from autobound.catalog import compare, database, query, report
from autobound.workspace import source_file


class OfflineIndex(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        explicit = os.environ.get("AUTOBOUND_MECHANICS")
        cls.folder = Path(explicit).resolve() if explicit else query.newest()
        cls.lib = query.Library(cls.folder)
        scratch = tempfile.TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.index = database.export(cls.folder, Path(scratch.name)/"test.sqlite3")
        cls.db = sqlite3.connect(cls.index.as_uri()+"?mode=ro", uri=True)
        cls.addClassCleanup(cls.db.close)

    def one(self, stmt, *args):
        return self.db.execute(stmt, args).fetchone()[0]

    def test_draw_pairs(self):
        data = self.lib.load("lab","random_inputs")
        self.assertEqual(self.one("SELECT count(*) FROM draw_input"), 40)
        self.assertEqual(self.one("SELECT count(*) FROM draw_control"), 13)
        self.assertEqual(self.one("SELECT sum(lua_calls) FROM draw_control"), 0)
        self.assertEqual(self.one("SELECT sum(trials) FROM draw_input WHERE panel='ban'"), 6*6*4096)
        self.assertEqual(self.one("SELECT sum(trials) FROM draw_input WHERE panel='delay'"), 4*4096)
        self.assertEqual(self.one("SELECT count(*) FROM draw_input WHERE rate<>hits*1./trials "
                                  "OR gained+lost+both+neither<>trials OR discordance_p NOT BETWEEN 0 AND 1"),0)
        self.assertEqual(self.one("SELECT count(*) FROM journey_spin_calls"),self.one("SELECT count(*) FROM journey_draw"))
        self.assertEqual(self.one("SELECT count(*) FROM journey_calls"),self.one("SELECT count(*) FROM journey_wave"))
        self.assertEqual(self.one("SELECT sum(door<0 OR formation<0 OR combat<0) FROM journey_calls"),0)
        arms = query.random_request(self.lib,"ban/W")
        self.assertEqual(len(arms),6)
        self.assertLess(arms["W/D"]["direct"],arms["W/A"]["direct"])
        for tag in ("ban/W/A/1024","delay/1/1","repeat/skipL/13"):
            out = query.random_request(self.lib,tag)
            self.assertEqual(query.resolve(out["source"],self.lib.load),out["sample"])
        for tag in ("ban/W/W","delay/2/0","repeat/skipL/25","ban/T","delay/16","delay/1/22/1"):
            with self.assertRaises(ValueError):
                query.random_request(self.lib,tag)
        for time in data["delays"].values():
            self.assertLessEqual(time["win"]["count"], data["hindsight"]["delay"])

    def test_masks(self):
        self.assertEqual(self.one("SELECT count(*) FROM direct_jackpot"),3696)
        self.assertEqual(self.one("SELECT count(*) FROM jackpot_cycle"),924)
        self.assertEqual(self.one("SELECT count(*) FROM jackpot_mask"),1150)
        self.assertEqual(self.one("SELECT count(*) FROM jackpot_mask WHERE treatment='full'"),1024)
        self.assertEqual(self.one("SELECT count(*) FROM jackpot_mask WHERE guaranteed<>"
                                  "CASE WHEN grid='JJJJJJJJJ' THEN 0 ELSE copies END"),0)
        self.assertEqual(self.one("SELECT count(*) FROM jackpot_mask WHERE guaranteed>0 AND golden IS NOT NULL "
                                  "AND substr(grid,golden,1)='J'"),0)
        self.assertEqual(self.one("SELECT sum(bodies) FROM jackpot_mask"),self.one("SELECT count(*) FROM jackpot_grant"))
        self.assertEqual(self.one("SELECT sum(guaranteed+other_prisms) FROM jackpot_mask"),
                         self.one("SELECT count(*) FROM jackpot_grant WHERE grade='prism'"))
        self.assertEqual(self.one("SELECT sum(guaranteed) FROM jackpot_mask"),
                         self.one("SELECT count(*) FROM jackpot_grant WHERE forced"))

    def test_entry_and_contact(self):
        self.assertEqual(self.one("SELECT count(*) FROM entry_clock"),288)
        self.assertEqual(self.one("SELECT count(*) FROM wipe_case"),144)
        self.assertEqual(self.one("SELECT count(*) FROM enemy_contact"),42)
        self.assertEqual(self.one("SELECT sum(direct+skills+other) FROM enemy_contact"),
                         self.one("SELECT count(*) FROM enemy_hit"))
        self.assertEqual(self.one("SELECT sum(damage) FROM enemy_contact"),self.one("SELECT sum(damage) FROM enemy_hit"))
        self.assertEqual(self.one("SELECT count(*) FROM entry_clock WHERE mode='native' AND hz=60 AND "
                                  "entry_tick<>CASE WHEN wave%10=5 THEN 151 ELSE 64 END"),0)
        self.assertEqual(self.one("SELECT count(*) FROM trait_trigger"),196)
        self.assertEqual(self.one("SELECT sum(dealt) FROM trait_trigger"),self.one("SELECT sum(damage) FROM trait_hit"))
        self.assertEqual(self.one("SELECT count(*) FROM cloak_contact"),360)
        self.assertEqual(self.one("SELECT sum(blocked) FROM cloak_contact"),20)
        self.assertEqual(self.one("SELECT count(*) FROM cloak_contact WHERE blocked AND "
                                  "(enemy='Goblin' OR symbol NOT IN ('A','M') OR position>level)"),0)

    def test_transfer_controls(self):
        self.assertEqual(self.one("SELECT count(*) FROM donation"),465)
        self.assertEqual(self.one("SELECT count(DISTINCT signature) FROM donation"),31)
        self.assertEqual(self.one("SELECT count(*) FROM donation WHERE signature<>granted OR grant_level<>1"),0)
        self.assertEqual(self.one("SELECT count(*) FROM fortify_contact"),606)
        self.assertEqual(self.one("SELECT count(*) FROM amplify_area"),168)
        self.assertEqual(self.one("SELECT count(*) FROM journey_seal WHERE triggered AND symbol='Joker'"),0)
        self.assertEqual(self.one("SELECT count(DISTINCT sample) FROM seal_control"),189)
        self.assertEqual(self.one("SELECT count(*) FROM seal_control WHERE forced=3 AND "
                                  "(wave<>before_wave OR before_symbol<>symbol OR symbol='Joker')"),0)
        self.assertEqual(self.one("SELECT symbol FROM seal_control WHERE sample='Joker/A/retry/none' AND position=3"),"A")

    def test_trios(self):
        from autobound.mechanics.combat import trios
        self.assertEqual(self.one("SELECT count(*) FROM trio_test"), 148)
        self.assertEqual(self.one("SELECT count(*) FROM trio_trial"), 148*len(trios.SEEDS))
        self.assertEqual(self.one("SELECT count(*) FROM trio_interaction"), 16)
        self.assertEqual(self.one("""SELECT count(*) FROM trio_pair p
                       JOIN trio_test t ON t.sample=p.sample JOIN trio_test r ON r.sample=p.reference
                       WHERE t.victories-r.victories<>p.stronger-p.weaker OR r.wave<>t.wave
                       OR p.stronger+p.weaker+p.tied<>r.trials OR p.same_choices<>t.trials"""), 0)
        arms = query.trio_request(self.lib, "share/100")
        self.assertEqual(len(arms), 13)
        costs = query.trio_request(self.lib, "150/5/10")
        self.assertTrue(all(t["essence"] <= 10 and t["prism"] <= 5 for t in costs.values()))
        group = "share221/100/100"
        info = query.trio_request(self.lib, "share221/100", True)[group]
        self.assertEqual(info["cost"]["donor_count"], 65)
        self.assertEqual(info["contrasts"][group+"/five on W"]["control"], "share500/100/100")
        with self.assertRaises(ValueError):
            query.trio_request(self.lib, "share555/100/5")

    def test_definition_coverage(self):
        data = self.lib.load("lab", "coverage")
        self.assertEqual(set(self.lib.index), set(data))
        self.assertEqual(len(data), self.one("SELECT count(*) FROM coverage"))
        gaps = query.coverage_request(self.lib, "flagged/imprint")
        self.assertEqual(sorted(k for k, v in gaps.items() if "no direct signature" in v["flags"]),
                         ["amplify", "fortify"])
        code = "form/A/prism/3.1.1"
        rec = query.coverage_request(self.lib, code, True)
        self.assertEqual(rec["paths"]["coverage"], "lab/coverage.json#/form:A~1prism~13.1.1")
        self.assertEqual(query.resolve(rec["paths"]["coverage"], self.lib.load), data["form:A/prism/3.1.1"])
        totals = query.coverage_request(self.lib)
        for kind, *fields in self.db.execute("SELECT * FROM coverage_summary"):
            self.assertEqual(fields, list(totals[kind].values()))
        self.assertEqual(totals["quest"]["targeted"], 68)
        self.assertEqual(totals["skill"]["screened"], 125)
        self.assertEqual(totals["core"]["signal"], 7)
        self.assertEqual(self.one("SELECT count(*) FROM unbound_screen"), 240)
        self.assertEqual(self.one("SELECT sum(changed) FROM unbound_screen WHERE imprint='fortify'"), 120)
        self.assertEqual(self.one("SELECT sum(cases) FROM coverage WHERE kind='awakening'"), 699)

    def test_assignment_models(self):
        self.assertEqual(self.one("SELECT count(*) FROM manual_case"), 2146)
        self.assertEqual(self.one("SELECT count(*) FROM manual_case WHERE hp+deficit<>maximum"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM watchtower"), 475)
        self.assertEqual(self.one("SELECT sum(mounted) FROM watchtower WHERE treatment='default'"), 55)
        self.assertEqual(self.one("SELECT count(*) FROM watchtower WHERE mounted AND NOT eligible"), 0)
        self.assertEqual(self.one("SELECT count(DISTINCT skill) FROM bloom_ratio WHERE ratio>0"), 54)
        self.assertEqual(self.one("SELECT count(*) FROM bloom_delivery"), 144)
        self.assertEqual(self.one("SELECT count(*) FROM bloom_delivery WHERE level=0 AND credited>0"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM golem"), 176)
        self.assertEqual(self.one("SELECT count(DISTINCT sample) FROM shield_step"), 172)
        t = query.training_request(self.lib, "A09/444444/2632", True)
        self.assertTrue(t["matched_fixture"])
        self.assertEqual((t["measured"]["hp"],t["measured"]["maxhp"]), (464,604))
        rev = query.training_request(self.lib, "A/prism/3.1.1/432143/2632/rev")
        self.assertEqual(rev["prediction"]["gear"][0]["id"], "36")
        self.assertAlmostEqual(rev["prediction"]["actor"]["dmg"],rev["measured"]["dmg"])
        self.assertFalse(query.training_request(self.lib, "A09/121212/26")["matched_fixture"])
        for bad in ("WOO","A09/000","A09/333333/00","A09/333333/26/side"):
            with self.assertRaises(ValueError):
                query.training_request(self.lib,bad)

    def test_support_roles(self):
        self.assertEqual(self.one("SELECT count(*) FROM support_cast"), 42)
        self.assertEqual(self.one("SELECT sum(heals+deliveries) FROM support_cast"),
                         self.one("SELECT count(*) FROM support_event"))
        self.assertAlmostEqual(self.one("SELECT sum(healed) FROM support_cast"),
                               self.one("SELECT sum(actual) FROM support_event WHERE effect='heal'"))
        self.assertEqual(self.one("SELECT count(*) FROM support_event WHERE target=1"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM undead_reinforcement"), 150)
        self.assertEqual(self.one("SELECT count(DISTINCT sample) FROM undead_reinforcement"), 42)
        stamps = self.db.execute("SELECT tick FROM undead_reinforcement WHERE sample='legion_of_the_dead/7/0' "
                                 "ORDER BY position").fetchall()
        self.assertEqual([k for k, in stamps], [19,19,19,573,573,1127])

    def test_settlement_controls(self):
        self.assertEqual(self.one("SELECT count(*) FROM hammer_stop"), 2688)
        self.assertEqual(self.one("SELECT sum(aligned) FROM hammer_stop WHERE timing='aligned'"), 64)
        self.assertEqual(query.hammer_request(self.lib,"assisted/aligned")["all_aligned"], 16)
        self.assertEqual(len(query.hammer_request(self.lib,"assisted/137/18")["reserved"]), 4)
        self.assertEqual(self.one("SELECT count(*) FROM golden_draw"), 424)
        self.assertEqual(self.one("SELECT sum(bodies) FROM golden_draw"), self.one("SELECT count(*) FROM golden_unit"))
        self.assertEqual(self.one("SELECT sum(guaranteed+promoted+rolled) FROM golden_draw"),
                         self.one("SELECT count(*) FROM golden_unit WHERE final_grade='prism'"))
        self.assertEqual(self.one("SELECT count(*) FROM golden_unit WHERE grin AND (forced OR copy<>1)"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM golden_draw WHERE substr(grid,actual,1)='J'"), 0)
        f = query.golden_request(self.lib,"WJWWWWWWW/5/2/0/0/1",True)
        self.assertIn(f["example"]["key"],f["evidence"])
        self.assertAlmostEqual(f["beyond_guaranteed"], .046011666766328)
        self.assertAlmostEqual(self.one("SELECT extra_probability FROM golden_draw WHERE sample=?",
                                        f["example"]["key"]), f["beyond_guaranteed"])

    def test_expansion_links(self):
        for table in ("manual_case","bloom_ratio","bloom_delivery","watchtower","golem","shield_step",
                      "support_cast","support_event","undead_reinforcement","golden_draw","golden_unit",
                      "hammer_stop","journey_panel","field_layout","journey_training","allocation","allocation_rule"):
            for (ref,) in self.db.execute("SELECT source_path FROM "+table+" LIMIT 3"):
                self.assertIsNotNone(query.resolve(ref,self.lib.load),ref)

    def test_panels_and_allocation(self):
        from autobound.mechanics.journey import road
        self.assertEqual(self.one("SELECT count(*) FROM field_layout"),5)
        self.assertEqual(self.one("SELECT width FROM field_layout WHERE variant='field'"),380)
        self.assertEqual(self.one("SELECT count(*) FROM journey_training"),len(road.SEEDS)*len(road.TRAINING))
        self.assertEqual(self.one("SELECT count(*) FROM journey_training WHERE matched AND "
                                  "first_difference<first_prism"),0)
        parts = self.lib.load("lab", "road_panels")
        for p, name, count, after, received, deployed in self.db.execute(
                "SELECT panel, policy, starts, through_40, received, deployed FROM journey_by_panel"):
            panel = parts[name][p]
            self.assertEqual(count,panel["n"])
            self.assertEqual(after,panel["still_active"]["40"]["count"])
            self.assertEqual(received,panel["first_event"]["new_prism"]["count"])
            self.assertEqual(deployed,panel["first_event"]["developed"]["count"])
        view = query.allocation_request(self.lib)
        self.assertEqual(view["count"], self.one("SELECT count(*) FROM allocation"))
        self.assertEqual(self.one("SELECT count(*) FROM allocation WHERE kind='group'"),
                         self.one("SELECT count(*) FROM prism_group"))
        self.assertEqual(self.one("SELECT count(*) FROM allocation WHERE kind='unit'"),
                         self.one("SELECT count(*) FROM prism_growth"))
        self.assertEqual(self.one("SELECT count(*) FROM allocation_rule"), 5*view["count"])
        self.assertFalse(self.one("SELECT count(*) FROM allocation JOIN allocation_rule USING(example) "
                                  "WHERE budget<best_field OR method='hindsight' AND budget<>final_field"))
        if view["count"]:
            key = next(iter(view["results"]))
            t = query.allocation_request(self.lib,key,True)
            self.assertEqual(query.resolve(t["evidence"],self.lib.load), t["example"])
            self.assertEqual(t["example"]["limit"], view["results"][key]["final"]["hindsight"])

    def test_rarity_and_costs(self):
        from autobound.mechanics.roster import rarity
        total = len(list(rarity.panel())) * len(rarity.SEEDS)
        self.assertEqual(self.one("SELECT count(*) FROM grade_battle"), total)
        self.assertEqual(self.one("SELECT sum(tests) FROM grade_summary"), total)
        for plan, cost in self.lib.load("lab", "grade_inputs").items():
            self.assertEqual(self.one("SELECT sum(bodies) FROM grade_donor WHERE plan=?", plan), cost["bodies"])
        for k, p in self.lib.load("lab", "grade_pairs").items():
            key, w = k.rsplit("/", 1)
            stats = self.db.execute("SELECT count(*), sum(same_spawns), sum(relative_win>0), sum(relative_win<0) "
                                    "FROM grade_battle WHERE plan=? AND wave=?", (key, w)).fetchone()
            self.assertEqual(stats, (p["all"]["n"], p["same_spawns"]["n"], p["all"]["better"], p["all"]["worse"]))
        self.assertEqual(self.one("SELECT count(*) FROM grade_summary WHERE arm='prism' AND (better OR worse)"), 0)
        info = query.rarity_request(self.lib, "w1/majesty/31", True)
        self.assertEqual(info["inputs"]["W1/majesty/31"]["donor_grades"]["prism"], 5)
        self.assertEqual({k.split("/")[1] for k in info["outcomes"]}, {"majesty"})
        self.assertFalse(any(v["grade"] != "legendary" for v in query.rarity_request(self.lib, "M08")["inputs"].values()))
        with self.assertRaises(ValueError):
            query.rarity_request(self.lib, "J1/majesty")

    def test_skill_evidence(self):
        self.assertEqual(self.one("SELECT count(*) FROM skill_evidence"), 125)
        self.assertEqual(self.one("SELECT count(DISTINCT skill) FROM skill_evidence"), 125)
        self.assertEqual(self.one("SELECT count(*) FROM skill_evidence WHERE activation='active'"), 115)
        self.assertEqual(self.one("SELECT count(*) FROM skill_condition"), 16)
        self.assertEqual(self.one("SELECT count(*) FROM skill_runtime JOIN form USING(code) "
                                  "WHERE primary_skill IS NOT skill"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM evidence WHERE kind='skill' AND label='runtime' AND sampled"), 125)
        for key, expected in (("abyssal_ray", 3), ("crushing_counter", 0), ("life_sap", .5)):
            self.assertEqual(self.one("SELECT duration FROM skill_evidence WHERE skill=?", key), expected)
            ref = self.one("SELECT source_path FROM skill_evidence WHERE skill=?", key)
            self.assertEqual(query.resolve(ref, self.lib.load)["runtime"]["_skillDataId"], key)

    def test_echo_timing(self):
        self.assertEqual(self.one("SELECT count(*) FROM echo_test"), 576)
        self.assertEqual(self.one("SELECT sum(on_next) FROM echo_test WHERE assisted=1"), 0)
        self.assertEqual(self.one("SELECT sum(on_entry) FROM echo_test WHERE ownership='late' AND first_free=0 "
                                  "AND ending='poor'"), 3)
        self.assertEqual(self.one("SELECT sum(on_next) FROM echo_test WHERE first_free=1"), 0)

    def test_draw_phases(self):
        self.assertEqual(self.one("SELECT count(*) FROM journey_board"),
                         self.one("SELECT count(*) FROM journey_draw WHERE allowed"))
        self.assertEqual(self.one("SELECT sum(units) FROM journey_stage"), self.one("SELECT sum(joined) FROM journey_draw"))
        self.assertEqual(self.one("SELECT sum(guaranteed) FROM journey_stage"), self.one("SELECT sum(guaranteed) FROM journey_run"))
        self.assertEqual(self.one("SELECT count(*) FROM journey_stage WHERE credit<>jackpot*2"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM journey_stage JOIN journey_board USING(run,wave,position) "
                                  "WHERE seq=1 AND (board<>visible OR phase<>'draw')"), 0)

    def test_journey_inputs(self):
        from autobound.mechanics.journey import road
        n = len(road.POLICIES)*len(road.SEEDS)
        self.assertEqual(self.one("PRAGMA user_version"), 11)
        self.assertEqual(self.one("SELECT count(*) FROM journey_run"), n+2)
        self.assertEqual(self.one("SELECT sum(runs) FROM journey_summary"), n)
        self.assertEqual(self.one("SELECT count(*) FROM journey_target"), 8*(len(road.POLICIES)+2))
        self.assertEqual(self.one("SELECT count(*) FROM journey_run WHERE terminal=0 AND last_wave<>horizon"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM journey_wave"), self.one("SELECT sum(waves) FROM journey_run"))
        self.assertEqual(self.one("SELECT count(*) FROM journey_draw WHERE allowed"), self.one("SELECT sum(draws) FROM journey_run"))
        self.assertEqual(self.one("SELECT sum(charge) FROM journey_draw"), self.one("SELECT sum(paid_gold) FROM journey_run"))
        self.assertEqual(self.one("SELECT sum(new_prism) FROM journey_run"),
                         self.one("SELECT count(*) FROM journey_source WHERE grade='prism'"))
        self.assertEqual(self.one("SELECT sum(bodies) FROM journey_wave"),
                         self.one("SELECT count(*) FROM journey_body"))
        self.assertEqual(self.one("SELECT count(*) FROM journey_choice WHERE origin='door' AND run='control/611' "
                                  "AND wave=40"), 1)
        self.assertEqual(self.one("SELECT count(*) FROM journey_transfer r LEFT JOIN journey_source s "
                                  "ON r.run=s.run AND r.donor=s.actor WHERE s.actor IS NULL AND r.run<>'control/611'"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM journey_body b JOIN journey_transfer t "
                                  "ON t.run=b.run AND t.donor=b.actor AND b.wave>=t.wave"), 0)
        self.assertEqual(self.one("SELECT sum(guaranteed) FROM journey_run"), self.one("SELECT sum(guaranteed) FROM journey_draw"))
        for k, row in self.lib.load("lab", "road_rates").items():
            self.assertEqual(self.one("SELECT count(*) FROM journey_wave w JOIN journey_run r USING(run) "
                                      "WHERE r.policy=?", k), row["totals"]["waves"])
            self.assertEqual(self.one("SELECT count(*) FROM journey_run WHERE policy=? AND terminal", k), row["terminal"])
            self.assertAlmostEqual(self.one("SELECT avg(survived) FROM journey_run WHERE policy=?", k), row["survived_mean"])

    def test_lever(self):
        results = query.lever_request(self.lib, "bloodline", True)
        self.assertEqual(self.one("SELECT count(*) FROM comeback_draw"), 6384)
        self.assertEqual(self.one("SELECT count(*) FROM reveal_credit"), 304)
        self.assertEqual(self.one("SELECT sum(at_reveal) FROM reveal_credit WHERE code='WWAAMWHDW'"), 4)
        self.assertEqual(self.one("SELECT sum(at_delivery) FROM reveal_credit WHERE code='WJJJJJJJJ'"), 32)
        for q in ("cash", "joker", "free"):
            self.assertEqual(self.one("SELECT final_wins FROM comeback_summary WHERE pending AND scenario=?", q), 512)
        sample = results["scenarios"]["bloodline/pending"]
        self.assertEqual(sample["erased"], self.one("SELECT erased FROM comeback_summary "
                                                    "WHERE scenario='bloodline' AND pending"))
        self.assertEqual(query.lever_request(self.lib, "HWSMMSSAS/W")["bloodline"]["layouts"], 84)

    def test_planned_position(self):
        counts = self.lib.load("lab", "target_counts")
        result = self.db.execute("SELECT * FROM journey_opportunity")
        keys = [c[0] for c in result.description]
        self.assertEqual(keys[0], "policy")
        for name,*values in result:
            self.assertEqual(values, [counts[name][k] for k in keys[1:]])
        self.assertEqual(self.one("SELECT count(*) FROM journey_opportunity"),len(counts))
        self.assertEqual(self.one("SELECT count(*) FROM journey_window"),
                         self.one("SELECT sum(waves) FROM journey_run WHERE fixture='from_start'"))
        self.assertEqual(self.one("SELECT count(*) FROM journey_window w LEFT JOIN journey_draw d "
                                  "USING(run,wave,position) WHERE (w.status='not_reached')<>(d.source_path IS NULL) "
                                  "OR (w.status='accepted')<>coalesce(d.allowed,0) OR w.paid<>coalesce(d.charge,0)"),0)
        self.assertFalse(counts["noHold"]["ready"])
        self.assertFalse(counts["noBet"]["bet"])

    def test_prism_groups(self):
        groups = query.group_request(self.lib, "", True)
        self.assertEqual(groups["draws"], self.one("SELECT count(*) FROM prism_group"))
        self.assertEqual(groups["draws"], self.one("SELECT count(*) FROM journey_draw d JOIN journey_run r "
                                                   "USING(run) WHERE r.fixture='from_start' AND prism>=2"))
        self.assertEqual(self.one("SELECT count(*) FROM prism_payout"),
                         self.one("SELECT count(*) FROM prism_growth WHERE origin LIKE 'draw%'"))
        self.assertEqual(self.one("SELECT count(*) FROM prism_payout p JOIN journey_source s USING(run,actor) "
                                  "WHERE p.wave<>s.wave OR origin<>'slot' OR grade<>'prism'"),0)
        self.assertEqual(self.one("SELECT count(*) FROM prism_group g JOIN journey_draw d USING(run,wave,position) "
                                  "WHERE g.size<>d.prism OR g.guaranteed<>d.guaranteed"),0)
        self.assertEqual(self.one("SELECT count(*) FROM prism_group WHERE completed_wave IS NOT NULL "
                                  "AND (best_field!=25*size OR supply_wave>completed_wave)"),0)
        if groups["draws"]:
            key = next(iter(groups["groups"]))
            self.assertEqual(query.group_request(self.lib,key,True)["groups"][key],groups["groups"][key])

    def test_recruited_prisms(self):
        view = query.growth_request(self.lib)
        self.assertEqual(view["recruited"], self.one("SELECT count(*) FROM prism_growth"))
        self.assertEqual(view["recruited"], self.one("SELECT sum(prism_total) FROM journey_summary"))
        self.assertEqual(self.one("SELECT count(*) FROM prism_deployment"),
                         self.one("SELECT count(*) FROM journey_body b JOIN journey_run r USING(run) "
                                  "WHERE r.fixture='from_start' AND b.grade='prism'"))
        self.assertEqual(self.one("SELECT coalesce(sum(transferred),0) FROM prism_material"),
                         self.one("SELECT coalesce(sum(transfers),0) FROM prism_growth"))
        self.assertEqual(self.one("SELECT count(*) FROM prism_deployment WHERE total=25"),
                         self.one("SELECT count(*) FROM journey_body b JOIN journey_run r USING(run) "
                                  "WHERE r.fixture='from_start' AND b.maxed"))
        self.assertFalse(query.growth_request(self.lib, "control/611")["actors"])
        if view["actors"]:
            key = next(iter(view["actors"]))
            detail = query.growth_request(self.lib, key, True)["actors"][key]
            self.assertEqual(len(detail["fields"]), detail["deployments"])

    def test_journey_queries(self):
        from autobound.mechanics.journey import road
        seed = road.SEEDS[0]
        self.assertEqual(query.journey_request(self.lib, "mixed", True)["seeds"], list(road.SEEDS))
        key = f"mixed/{seed}"
        result = query.journey_request(self.lib, key+"/W1", True)
        self.assertEqual(query.resolve(result["source"], self.lib.load), result["record"])
        self.assertEqual(result["wave"]["gold"], 550)
        self.assertEqual(query.journey_request(self.lib, "control/611/40")["wave"]["door"], "core")
        with self.assertRaises(ValueError):
            query.journey_request(self.lib, key+"/91")
        self.assertEqual(query.carry_request(self.lib, "jokerOnly")["fixed"], [])
        self.assertEqual(query.carry_request(self.lib, "jokerFirst")["fixed"], ["W"]*3)
        self.assertEqual(self.one("SELECT sum(forced_prism) FROM donor_carry"), 8)
        self.assertEqual(self.one("SELECT count(*) FROM inherit_test"), 283)
        self.assertEqual(self.one("SELECT count(*) FROM shop_refresh"), 800)
        self.assertEqual(self.one("SELECT count(*) FROM bounty_receipt"), 120)
        self.assertEqual(self.one("SELECT count(*) FROM bounty_hit"), 388)
        self.assertEqual(query.carry_request(self.lib, "majesty")[-1]["bonus"], 9)
        self.assertIn("inherited", self.lib.index["imprint:majesty"]["evidence"])

    def test_categories_and_aliases(self):
        counts = dict(self.db.execute("SELECT kind,count(*) FROM entity GROUP BY kind"))
        self.assertEqual(counts, Counter(x["kind"] for x in self.lib.index.values()))
        self.assertEqual(self.one("SELECT count(*) FROM item"), 42)
        self.assertFalse(self.one("SELECT count(*) FROM item WHERE id='12'"))
        self.assertTrue(self.one("SELECT count(*) FROM core WHERE id='12'"))
        self.assertEqual(self.one("SELECT name FROM prism WHERE owner='W09'"), "Phantom")
        self.assertEqual(self.one("SELECT id FROM alias WHERE kind='form' AND term='w09'"), "W/prism/3.1.1")
        self.assertNotEqual(self.one("SELECT name FROM entity WHERE kind='awakening' AND id='W09'"), "Phantom")
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())
        self.assertEqual(self.one("PRAGMA integrity_check"), "ok")
        self.assertEqual(self.one("SELECT count(*) FROM link"), sum(len(x["links"]) for x in self.lib.index.values()))
        self.assertEqual(self.one("SELECT count(*) FROM evidence"), sum(len(x["evidence"]) for x in self.lib.index.values()))
        self.assertEqual(self.one("SELECT count(*) FROM imprint_sources WHERE donor_grade IS NULL"), 2)
        self.assertEqual(self.one("SELECT count(*) FROM imprint_level"), 165)
        self.assertEqual(self.one("SELECT count(*) FROM prism WHERE imprint_slots=5"), 12)
        self.assertEqual(self.one("SELECT count(*) FROM item_level WHERE is_purchasable_level=0"), 42)
        self.assertEqual(self.one("SELECT group_concat(price) FROM (SELECT price FROM item_level "
                                  "WHERE item='01' AND is_purchasable_level ORDER BY level)"), "2.0,3.0,4.0")
        self.assertEqual(self.one("SELECT count(*) FROM wave WHERE gatekeeper"), 19)

    def test_trait_routes_and_rolls(self):
        self.assertEqual(self.one("SELECT COUNT(DISTINCT code) FROM trait_pool"), 155)
        self.assertEqual(self.one("SELECT COUNT(*) FROM trait_chance"), 62*2*32)
        self.assertEqual(self.one("SELECT COUNT(*) FROM trait_path"), 496)
        self.assertEqual(self.one("SELECT COUNT(*) FROM trait_path WHERE spawn=second OR spawn=third OR second=third"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM trait_sample WHERE n=8000"), 14*32)
        self.assertEqual(self.one("SELECT MAX(obtainable) FROM trait_chance WHERE trait='14'"), 0)
        self.assertEqual(self.one("SELECT MAX(obtainable) FROM trait_chance WHERE trait='22' AND owner='W09'"), 0)
        self.assertAlmostEqual(self.one("SELECT last_variant FROM trait_chance WHERE trait='22' "
                                        "AND owner='W10' AND profile='full'"), 0.008084888006963577)
        self.assertTrue(self.one("SELECT COUNT(*) FROM trait_pool WHERE trait='32' AND profile='full'") > 0)

    def test_stones_and_quest_refresh(self):
        self.assertEqual(self.one("SELECT COUNT(DISTINCT stone) FROM stand_offer WHERE show_menu"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM stand_payment WHERE scenario='exact' AND received_slot>0"), 12)
        self.assertEqual(self.one("SELECT COUNT(*) FROM stand_offer WHERE position=4 AND profile='two' AND stone IS NULL"), 256)
        self.assertEqual(self.one("SELECT COUNT(*) FROM stone_use WHERE claimed=1"), 83)
        self.assertEqual(self.one("SELECT COUNT(*) FROM stone_use WHERE scenario='spent' AND follow_started=0"), 15)
        self.assertEqual(self.one("SELECT COUNT(*) FROM stone_use WHERE gold_before<>settled_gold OR "
                                  "spins_before<>settled_spins"), 0)
        self.assertEqual(self.one("SELECT MIN(rank) FROM stone_actor WHERE stone='22'"), 3)
        self.assertEqual(self.one("SELECT COUNT(*) FROM quest_conflict WHERE quest<other"), 124)
        self.assertEqual(self.one("SELECT cbs FROM quest_panel WHERE wave=41"), 2711)
        self.assertEqual(self.one("SELECT SUM(used_late) FROM quest_refresh WHERE scenario='complete' "
                                  "AND offered_wave_after=wave+1"), 24)

    def test_progression(self):
        self.assertEqual(self.one("SELECT count(*) FROM upgrade_effect"), 115)
        self.assertEqual(self.one("SELECT count(*) FROM grade_research"), 256)
        self.assertEqual(self.one("SELECT sum(prism_open) FROM grade_research"), 144)
        self.assertAlmostEqual(self.one("SELECT max(prism) FROM grade_research"), .001)
        self.assertEqual(self.one("SELECT count(*) FROM unlock_probe WHERE kind='trait' "
                                  "AND profile='all' AND NOT forced_roll"), 1)
        self.assertEqual(self.one("SELECT forced_roll FROM unlock_probe WHERE kind='trait' "
                                  "AND profile='all' AND id='14'"), 0)
        self.assertEqual(self.one("SELECT available FROM unlock_probe WHERE kind='stone' "
                                  "AND id='21' AND profile='both'"), 1)
        self.assertEqual(self.one("SELECT count(*) FROM prism_progress"), 132)
        self.assertEqual(self.one("SELECT sum(donors) FROM prism_progress"),
                         self.one("SELECT count(*) FROM prism_intake"))
        self.assertEqual(self.one("SELECT count(*) FROM prism_decision"), 660)
        self.assertEqual(self.one("SELECT count(*) FROM prism_progress WHERE mode='default' "
                                  "AND rank2=15 AND rank3=26 AND first_pick=27 AND third_pick=62"), 12)
        self.assertEqual(self.one("SELECT count(*) FROM prism_progress WHERE mode='rare' "
                                  "AND first_pick=rank3 AND donors=44"), 12)
        self.assertEqual(self.one("SELECT count(*) FROM door_pool"), 97)
        self.assertEqual(self.one("SELECT count(*) FROM door_grant"), 72)
        self.assertEqual(self.one("SELECT count(*) FROM door_fate"), 1261)
        self.assertEqual(self.one("SELECT gain FROM door_fate WHERE wave=80 AND panel='nnn'"), 2)
        self.assertEqual(self.one("SELECT count(*) FROM door_grant WHERE wave=80 AND delay=0 "
                                  "AND confirmations=3 AND delay_after=20"), 2)
        self.assertEqual(self.one("SELECT medal FROM local_score WHERE wave=90 AND progress=0"), "gold")
        self.assertEqual(self.one("SELECT value FROM local_score WHERE wave=90 AND progress=99"), 9099)

    def test_observations(self):
        self.assertEqual(self.one("SELECT count(*) FROM form_screen"), 155)
        self.assertEqual(self.one("SELECT count(*) FROM imprint_screen"), 1020)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_screen"), 2097)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_screen WHERE stage=3 AND mode='triple'"), 699)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_pool"), 699)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_stage"), 2097)
        self.assertEqual(self.one("SELECT count(*) FROM faction_screen"), 120)
        self.assertEqual(self.one("SELECT count(*) FROM boss_screen"), 66)
        self.assertEqual(self.one("SELECT count(*) FROM arena WHERE test='item'"), 439)
        self.assertEqual(self.one("SELECT count(*) FROM arena WHERE test='trait'"), 249)
        for path, owner, ticks in self.db.execute("SELECT source_path,owner,ticks FROM arena"):
            row = query.resolve(path, self.lib.load)
            self.assertEqual((row["actor"], row["ticks"]), (owner, ticks))
        cases = self.lib.load("lab", "trial_rates")["setup_trials"]
        self.assertEqual(self.one("SELECT count(*) FROM setup_core"), 8*len(cases))
        for k, x in cases.items():
            rate = self.one("SELECT rate FROM setup WHERE scenario=?", k)
            self.assertAlmostEqual(rate, x["overall"]["total"]["rate"])
            self.assertEqual({r[0] for r in self.db.execute("SELECT core FROM setup_core WHERE scenario=?", (k,))},
                             set(x["ids"]))

    def test_awakening_contrasts(self):
        self.assertEqual(self.one("SELECT count(*) FROM awakening_response"), 699)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_coverage"), 177)
        self.assertEqual(self.one("SELECT sum(contrasted) FROM awakening_coverage"), 699)
        self.assertEqual(self.one("SELECT sum(changes) FROM awakening_response"),
                         self.one("SELECT count(*) FROM awakening_change"))
        self.assertEqual(self.one("SELECT selected FROM awakening_change WHERE candidate='M27' "
                                  "AND channel='native' AND metric='maxHP'"), 1170)
        self.assertEqual(self.one("SELECT count(DISTINCT owner) FROM awakening_change WHERE candidate='S12' "
                                  "AND selected=8 AND metric='firstRequest'"), 9)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_change WHERE selected_type='boolean' "
                                  "AND delta IS NOT NULL"), 0)
        for owner, path, probe in self.db.execute("SELECT owner,prepared_path,probe_path FROM awakening_response"):
            self.assertEqual(query.resolve(path, self.lib.load)["selected"]["actor"], owner)
            self.assertFalse(query.resolve(probe, self.lib.load)["control"]["hit"])

    def test_cast_evidence(self):
        self.assertEqual(self.one("SELECT count(*) FROM awakening_response WHERE delivery_path IS NOT NULL"), 22)
        self.assertEqual(self.one("SELECT count(DISTINCT candidate) FROM awakening_change WHERE channel='delivery'"), 22)
        self.assertEqual(self.one("SELECT count(*) FROM rain_pair"), 24)
        self.assertEqual(self.one("SELECT count(*) FROM rain_arrow"), 240)
        self.assertEqual(self.one("SELECT sum(strikes) FROM rain_cast"), self.one("SELECT sum(struck) FROM rain_arrow"))
        self.assertEqual(self.one("SELECT selected_damage FROM rain_pair WHERE scene='1/true/6/fixed'"), 325)
        self.assertEqual(self.one("SELECT selected_damage FROM rain_pair WHERE scene='1/false/6/fixed'"), 65)
        for damage, path in self.db.execute("SELECT damage,path FROM rain_cast"):
            self.assertEqual(query.resolve(path, self.lib.load)["sum"], damage)
        for owner, path in self.db.execute("SELECT owner,delivery_path FROM awakening_response WHERE delivery_path IS NOT NULL"):
            self.assertEqual(query.resolve(path, self.lib.load)["control"]["owner"], owner)

    def test_choices_and_payouts(self):
        self.assertEqual(self.one("SELECT count(*) FROM awakening_path"), 68838)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_sets"), 11473)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_range"), 2097)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_lookups"), 699)
        missed = sum(len(d["no_lookups"]) for k, d in self.lib.load("lab", "identifier_index").items()
                     if k.startswith("awakening:"))
        self.assertEqual(self.one("SELECT count(*) FROM awakening_lookups WHERE observed_modes=0"), missed)
        self.assertEqual(self.one("SELECT count(*) FROM awakening_probe"), 699)
        self.assertEqual(self.one("SELECT sum(changed_metrics) FROM awakening_lookups"),
                         self.one("SELECT count(*) FROM awakening_metric WHERE delta!=0"))
        self.assertAlmostEqual(self.one("SELECT min(selected) FROM awakening_metric "
                                        "WHERE candidate='A02' AND metric='ground_45'"), 116)
        self.assertEqual(self.one("SELECT count(*) FROM game_method"),
                         len(self.lib.load("lab", "callback_links")))
        self.assertEqual(self.one("SELECT count(*) FROM payout"), 614)
        self.assertEqual(self.one("SELECT count(*) FROM payout WHERE summons!=(SELECT count(*) "
                                  "FROM payout_member m WHERE m.payout=id)"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM payout WHERE guaranteed!=(SELECT count(*) "
                                  "FROM payout_member m WHERE m.payout=id AND m.forced_step IS NOT NULL)"), 0)
        self.assertEqual(self.one("SELECT max(guaranteed) FROM payout WHERE board='JJJJJJJJJ'"), 0)
        self.assertEqual(self.one("SELECT max(guaranteed) FROM payout WHERE board='WJJJJJJJJ'"), 2)
        for path, board in self.db.execute("SELECT source_path,board FROM payout"):
            self.assertEqual(query.resolve(path, self.lib.load)["code"], board)

    def test_offer_probabilities(self):
        self.assertEqual(self.one("SELECT cumulative FROM core_window WHERE selection=8"), 110)
        self.assertEqual(self.one("SELECT count(*) FROM core_offer"), 640)
        self.assertEqual(self.one("SELECT count(*) FROM bundle_odds"), 360)
        self.assertEqual(self.one("SELECT count(*) FROM shop_pool"), 192)
        self.assertEqual(self.one("SELECT count(*) FROM shop_offer"), 210)
        self.assertEqual(self.one("SELECT count(*) FROM reroll"), 336)
        self.assertEqual(self.one("SELECT sum(trials) FROM offer_sample"), 160000)
        self.assertEqual(self.one("SELECT count(*) FROM core_eligibility"), 34)
        self.assertEqual(self.one("SELECT common FROM shop_pool WHERE wave=41 AND sold_out='R'"), .58)
        self.assertAlmostEqual(self.one("SELECT base FROM core_offer WHERE core='15' "
                                        "AND machine='nudge' AND selection=1"), .18*3/13)
        self.assertAlmostEqual(self.one("SELECT rate_up FROM core_offer WHERE core='22' "
                                        "AND machine='blast' AND selection=8"), (1-.93**3)*(.30+.70/3))
        for name, rate in self.db.execute("SELECT scenario,two_redraws FROM bundle_odds WHERE best_pair"):
            self.assertAlmostEqual(rate,self.lib.load("lab","set_odds")[name]["best"])

    def test_core_replacements_and_items(self):
        self.assertEqual(self.one("SELECT count(*) FROM core_path"), 240)
        self.assertEqual(self.one("SELECT sum(two_redraws) FROM core_path WHERE started_with='empty' "
                                  "AND last_choice<8"), 0.)
        self.assertEqual(self.one("SELECT min(two_redraws) FROM core_path WHERE started_with=scenario"), 1.)
        for name, p, path in self.db.execute("SELECT scenario,two_redraws,source_path FROM core_path "
                                             "WHERE started_with='empty' AND last_choice=8"):
            self.assertAlmostEqual(p, self.lib.load("lab", "set_odds")[name]["best"])
            self.assertEqual(query.resolve(path,self.lib.load)["probability"][-1],p)
        self.assertEqual(self.one("SELECT count(*) FROM admission WHERE interest_cap=50 AND gold=250 "
                                  "AND chalice=300 AND final_gold=570 AND before_core=270"), 1)
        self.assertEqual(self.one("SELECT count(*) FROM roster_capacity"), 152)
        self.assertEqual(self.one("SELECT free FROM roster_capacity WHERE bodies=7 AND bonus=3 AND heavy=1"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM core_transaction"), 278)
        self.assertEqual(self.one("SELECT count(*) FROM removal WHERE granted IS NOT NULL"), 80)
        self.assertEqual(dict(self.db.execute("SELECT DISTINCT rarity,refund FROM removal")),
                         dict(C=0, U=1, R=2, L=3))
        self.assertEqual(self.one("SELECT count(*) FROM item_trade"), 1972)
        self.assertEqual(self.one("SELECT count(DISTINCT item) FROM item_trade"), 42)
        self.assertTrue(self.one("SELECT count(*) FROM item_trade WHERE outcome='upgraded' AND capacity=owned"))
        self.assertFalse(self.one("SELECT count(*) FROM item_trade WHERE outcome='bought' AND prior_count=capacity"))
        self.assertEqual(self.one("SELECT spent FROM item_trade WHERE operation='cycle' AND action='delete' "
                                  "AND item='01' AND used AND refund_rate=0.8"), -7)
        for path, cash, level in self.db.execute("SELECT source_path,after_cash,level FROM item_trade"):
            receipt = query.resolve(path, self.lib.load)
            self.assertEqual((receipt["cash"], receipt["level"]), (cash, level))

    def test_field_trials(self):
        rates = self.lib.load("lab", "formation_rates")
        self.assertEqual(self.one("SELECT count(*) FROM field_case"), len(rates))
        self.assertEqual(self.one("SELECT count(*) FROM field_trial"), sum(x["wins"]["trials"] for x in rates.values()))
        self.assertEqual(self.one("SELECT count(*) FROM field_actor"), self.one("SELECT sum(occupied) FROM field_trial"))
        self.assertEqual(self.one("SELECT count(*) FROM field_enemy"), self.one("SELECT sum(spawns) FROM field_trial"))
        self.assertFalse(self.one("SELECT count(*) FROM field_trial WHERE occupied>slot_limit OR outcome='interrupted'"))
        self.assertFalse(self.one("SELECT count(*) FROM field_case c WHERE wins<>(SELECT count(*) FROM field_trial t "
                                  "WHERE t.scenario=c.scenario AND t.outcome='victory')"))
        self.assertEqual(self.one("SELECT sum(copies) FROM formation_donor WHERE team='soulTeam' AND grade='prism'"), 75)
        self.assertEqual(self.one("SELECT count(*) FROM formation_imprint"), 5*self.one("SELECT sum(size) FROM formation"))
        self.assertEqual(self.one("SELECT count(*) FROM field_pair"),
                         sum(len(r["trials"]) for r in self.lib.load("lab", "formation_pairs").values()))
        for path, scenario in self.db.execute("SELECT source_path,scenario FROM field_case"):
            self.assertEqual(query.resolve(path, self.lib.load), rates[scenario])

    def test_poison(self):
        self.assertEqual(self.one("SELECT count(*) FROM poison_case"), 93)
        self.assertEqual(self.one("SELECT sum(trials) FROM poison_case"), self.one("SELECT count(*) FROM poison_trial"))
        self.assertEqual(self.one("SELECT sum(pulses) FROM poison_case"), self.one("SELECT count(*) FROM poison_pulse"))
        self.assertEqual(self.one("SELECT sum(replacements) FROM poison_case"),
                         self.one("SELECT count(*) FROM poison_trial WHERE owner_after=2"))
        self.assertFalse(self.one("SELECT count(*) FROM poison_pulse WHERE hp_loss<>incoming"))
        self.assertEqual(self.one("SELECT expected_first FROM poison_case WHERE scenario='100/5/1/37'"), 9385)
        self.assertEqual(self.one("SELECT observed_next FROM poison_case WHERE scenario='100/5/1/37'"), 5631)
        for path, tick, amount in self.db.execute("SELECT source_path,tick,incoming FROM poison_pulse"):
            source = query.resolve(path, self.lib.load)
            self.assertEqual((tick, amount), (source["tick"], source["amount"]))

    def test_wave_resources(self):
        self.assertEqual(self.one("SELECT count(*) FROM donor_order"), 84)
        self.assertEqual(self.one("SELECT count(*) FROM wave_payment"), 237)
        self.assertEqual(self.one("SELECT count(*) FROM low_balance_quest"), 112)
        self.assertEqual(self.one("SELECT count(*) FROM leaf_charge WHERE admitted AND charged=quote"), 24)
        self.assertEqual(self.one("SELECT count(*) FROM leaf_charge WHERE charged>quote"), 6)
        self.assertFalse(self.one("SELECT count(*) FROM leaf_charge WHERE NOT retained AND "
                                  "(NOT crossed_wave OR NOT previous_paid OR previous_win OR admitted)"))
        self.assertEqual(self.one("SELECT max(gold_at_win) FROM low_balance_quest WHERE completed"), 200)
        self.assertEqual(self.one("SELECT sum(started) FROM next_spin WHERE x2=1 "
                                  "AND credits_at_start=0 AND carry=0"), 2)
        self.assertEqual(self.one("SELECT copies FROM donor_order WHERE first_wave=41 "
                                  "AND first_donor='Joker' AND second_donor='W' AND leaf=0"), 3)

    def test_read_only_examples(self):
        sql = source_file("examples.sql").read_text(encoding="utf-8")
        self.db.executescript(sql)

    def test_funded_attempts(self):
        source = self.lib.load("lab", "funded_rates")
        self.assertEqual(len(source), 60)
        self.assertEqual(self.one("SELECT count(*) FROM funded_core"), 8*len(source))
        self.assertEqual(self.one("SELECT count(DISTINCT target) FROM funded_session"), 6)
        self.assertEqual(self.one("SELECT sum(trials) FROM funded_price"),
                         self.one("SELECT sum(trials) FROM funded_session"))
        self.assertEqual(self.one("SELECT sum(guaranteed*occurrences) FROM funded_grant"),
                         self.one("SELECT sum(guaranteed) FROM funded_session"))
        self.assertEqual(self.one("SELECT sum(trials) FROM funded_charge"), sum(v["trials"] for v in source.values()))
        for k, left in (("reference", 200), ("hotSecond", 50), ("leafHot", 125)):
            self.assertEqual(self.one("SELECT mean_left FROM funded_session WHERE scenario=?", k), left)
        for k, path in self.db.execute("SELECT scenario,source_path FROM funded_session"):
            self.assertEqual(query.resolve(path, self.lib.load), source[k])

    def test_sessions_and_auras(self):
        source = self.lib.load("lab", "session_rates")
        self.assertEqual(self.one("SELECT count(*) FROM spin_charge"), 384)
        self.assertEqual(self.one("SELECT count(*) FROM aura_pair"), 288)
        self.assertEqual(self.one("SELECT count(*) FROM revival_chain"), 144)
        self.assertEqual(self.one("SELECT count(*) FROM session_core"), 8*len(source))
        self.assertEqual(self.one("SELECT sum(trials) FROM spin_session"), sum(x["trials"] for x in source.values()))
        self.assertEqual(self.one("SELECT max(blasts) FROM spin_session WHERE machine='blast' AND spin=1"), 0)
        self.assertEqual(self.one("SELECT max(returns) FROM revival_chain WHERE treatment='both'"), 1)
        self.assertEqual(self.one("SELECT min(first_delay) FROM revival_chain WHERE treatment='revival'"), 102)
        for scenario, path in self.db.execute("SELECT scenario,source_path FROM spin_session"):
            self.assertEqual(query.resolve(path, self.lib.load), source[scenario])

    def test_generated_guide_and_comparison(self):
        guide = report.render(self.lib)
        self.assertIn("reconstructed Nudge", guide)
        self.assertIn(self.lib.meta["catalog"], guide)
        for k in self.lib.load("lab", "setup_trials"):
            self.assertIn("| "+k+" |", guide)
        same = compare.compare(self.lib, self.lib)
        self.assertTrue(same["inputs_same"])
        self.assertEqual(same["definitions"], {})
        self.assertEqual(same["rule_outputs"], {})
        self.assertEqual(same["sampled_outputs"], {})
        self.assertEqual(same["openers"]["tests"], 0)
        self.assertEqual(same["sessions"]["tests"], 0)
        self.assertEqual(same["funded"]["tests"], 0)
        self.assertEqual(same["formations"]["totals"]["identical"], self.one("SELECT count(*) FROM field_trial"))
        self.assertEqual(same["formations"]["totals"]["outcome_changed"], 0)
        self.assertEqual(same["rarity"]["totals"]["identical"], self.one("SELECT count(*) FROM grade_battle"))
        self.assertEqual(same["rarity"]["totals"]["outcome_changed"], 0)
        self.assertEqual(same["trios"]["totals"]["identical"], self.one("SELECT count(*) FROM trio_trial"))
        self.assertEqual(same["journeys"]["first_changes"]["groups"], {})
        self.assertEqual(same["journeys"]["totals"]["duration_changed"], 0)
        self.assertEqual(same["journeys"]["totals"]["identical_summary"],
                         self.one("SELECT sum(runs) FROM journey_summary"))
        self.assertIn("tornHot", guide)
        first = {"count": 10, "trials": 100}
        second = {"count": 65, "trials": 100}
        c = compare.contrast(first, second, tests=20)
        self.assertAlmostEqual(c["difference"], .55)
        self.assertTrue(c["outside_interval"])
        self.assertFalse(compare.contrast(first, first)["outside_interval"])
        self.assertLess(c["low"], compare.contrast(first, second)["low"])
        self.assertEqual(compare.group_drift([1, 2, 3], [1, 4, 3])["example_keys"], ["1"])
        self.assertEqual(compare.delta_summary({"a": 1}, {"a": 2})["count"], 1)

    def test_changed_sources_and_output_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root/self.folder.name
            target = root/"offline.sqlite3"
            shutil.copytree(self.folder, folder)
            shutil.copytree(self.lib.catalog, root/self.lib.catalog.name)
            target.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):
                database.export(folder, target)
            self.assertEqual(target.read_bytes(), b"keep")
            with (folder/"forms.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError, "Input changed"):
                database.export(folder, root/"other.sqlite")
            self.assertFalse((root/"other.sqlite").exists())


if __name__ == "__main__":
    unittest.main()
