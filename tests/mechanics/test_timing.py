"""Frame boundaries for synthetic Stage 1 entry, wipeout and trait triggers."""
import unittest

from autobound.mechanics.combat import timing, triggers


class Timelines(unittest.TestCase):
    def test_entry(self):
        self.assertEqual(len(dict(timing.design())), 288)
        self.assertEqual(len(dict(timing.wipe_design())), 144)
        for hz, first, judge in ((30,32,75), (60,64,151), (120,127,301)):
            self.assertEqual(timing.entry(31, "native", hz), first)
            self.assertEqual(timing.entry(100, "native", hz), first)
            self.assertEqual(timing.entry(175, "native", hz), judge)
            self.assertEqual(timing.entry(15, "zero", hz), judge)
            self.assertEqual(timing.entry(10, "zero", hz), 1)
        self.assertEqual(timing.entry(5, "original", 60), 340)
        for bad in ((1,"native",50), (0,"native",60), (15,"unknown",60)):
            with self.assertRaises(ValueError):
                timing.entry(*bad)
        with self.assertRaises(ValueError):
            timing.elapsed_ticks(1,0)

    def test_wipeout(self):
        r = dict(delay=2.5,hz=60,sudden=True)
        self.assertEqual(timing.wipe_frame(r), 158)
        self.assertEqual(timing.wipe_frame(dict(r,death=100)), 257)
        self.assertEqual(timing.wipe_frame(dict(r,death=100,leak=230)), 230)
        self.assertEqual(timing.wipe_frame(dict(r,delay=0)), 32)
        self.assertIsNone(timing.wipe_frame(dict(r,sudden=False,leak=100)))

    def test_conditions(self):
        self.assertEqual(len({k for k,*_ in triggers.trait_grid()}), 196)
        for wave in (1, 5, 10, 31, 35, 40, 45, 100):
            for trait in ("20", "21"):
                hit = wave%10 == (5 if trait=="20" else 0)
                self.assertEqual(triggers.wave_bonus(trait, wave, .5), 1.5 if hit else 1)
