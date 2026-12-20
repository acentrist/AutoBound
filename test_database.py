"""SQLite export must reconcile with the hash-checked catalog and measurement stream."""
from collections import Counter
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

import compare
import database
import report
import query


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
        self.assertEqual(self.one("SELECT count(*) FROM bundle_odds"), 180)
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
        self.assertEqual(self.one("SELECT count(*) FROM core_path"), 120)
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
        sql = Path(__file__).with_name("examples.sql").read_text(encoding="utf-8")
        self.db.executescript(sql)

    def test_funded_attempts(self):
        source = self.lib.load("lab", "funded_rates")
        self.assertEqual(len(source), 51)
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
