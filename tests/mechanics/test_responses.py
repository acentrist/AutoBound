"""Contrast skill configuration, controlled contacts and real dispatches separately."""
import unittest

from autobound.mechanics.roster import responses


class AwakeningChanges(unittest.TestCase):
    def test_read_counters_and_random_draws_do_not_count(self):
        pair = {k: {"runtime": {}, "values": {"gain": 0}, "randomCalls": i,
                    "reads": {"near/has": i}} for i, k in enumerate(("selected", "control"))}
        probes = {k: {"measurements": {"damage": 100}} for k in pair}
        result = responses.match(probes, pair)
        self.assertEqual(result["changed"], 0)
        self.assertEqual(result["measured"], 2)

    def test_flag_added_and_missing_counterpart(self):
        values = responses.contrast({"hp": 100}, {"hp": 100 + 1e-12, "enabled": False})
        self.assertEqual(values, {"enabled": {"control": None, "selected": False}})
        self.assertFalse(responses.same(0, False))
        self.assertTrue(responses.same(1, 1.0))
        self.assertFalse(responses.scalars({"event": None}))
        self.assertFalse(responses.scalars({"dmg": float("nan")}))

    def test_native_emission_and_controlled_input(self):
        pair = {k: {"runtime": {"runtime.maxTargets": i+1}, "values": {"shield": i*40},
                    "native": {"outcomes": {"fireball": 50*i}}}
                for i, k in enumerate(("control", "selected"))}
        probes = {k: {"measurements": {"damage": 100}} for k in pair}
        result = responses.match(probes, pair)
        self.assertEqual(result["changes"]["native"]["fireball"]["delta"], 50)
        self.assertEqual(result["changes"]["prepared"]["maxTargets"]["delta"], 1)
        self.assertEqual(result["changes"]["contact"]["shield"]["delta"], 40)
        del pair["selected"]["native"]
        with self.assertRaisesRegex(ValueError, "Missing experimental arm"):
            responses.match(probes, pair)

    def test_unequal_contact_fields_are_invalid(self):
        pair = {k: {"runtime": {}, "values": {k: 0}} for k in ("control", "selected")}
        probes = {k: {"measurements": {}} for k in pair}
        with self.assertRaisesRegex(ValueError, "contact fields"):
            responses.match(probes, pair)

    def test_launch_and_miss_are_distinct(self):
        base = dict(inside=1, immune=False, spacing=6, free=True, hits={}, sum=0, retarget=0, started=20)
        a = dict(base, arrows={}, launched=0)
        b = dict(base, arrows=[dict(initial=1, target=1, land=81, struck=False)], cast=47, launched=1)
        row = responses.rain_summary({"sample": dict(control=a, selected=b)})["sample"]
        self.assertEqual(row["difference"], 0)
        self.assertEqual(row["control"]["connection"], "")
        self.assertEqual(row["selected"]["connection"], "-")
        self.assertIsNone(row["control"]["cast"])
        self.assertEqual(row["selected"]["landed"], 1)
        self.assertEqual(row["selected"]["hits"], 0)

    def test_external_delivery_is_measured_separately(self):
        pair = {k: {"runtime": {}, "values": {}} for k in ("control", "selected")}
        probes = {k: {"measurements": {}} for k in pair}
        shots = {key: {"outcomes": {"hits": i}, "updates": i} for i, key in enumerate(pair)}
        result = responses.match(probes, pair, shots)
        self.assertEqual(result["changed"], 1)
        self.assertEqual(result["changes"]["delivery"]["hits"]["delta"], 1)
        del shots["selected"]
        with self.assertRaisesRegex(ValueError, "Missing experimental arm"):
            responses.match(probes, pair, shots)
