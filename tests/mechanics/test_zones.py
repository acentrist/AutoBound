"""Test integer footprints against the legal Stage 1 unit centers."""
import unittest

from autobound.mechanics.combat import formations, zones


class ZoneControls(unittest.TestCase):
    def test_footprint(self):
        for item,x,radius,total in (("11",399,30,456),("40",279,28,987)):
            self.assertTrue(zones.contains(item,x-radius,197))
            self.assertFalse(zones.contains(item,x-radius-1,197))
            self.assertTrue(zones.contains(item,x,197))
            self.assertFalse(zones.contains(item,x,229))
            self.assertEqual(len(zones.cross_sections(item)), 2*radius+1)
            count = sum(zones.contains(item,i,j) for i in range(234,395) for j in range(174,245))
            self.assertEqual(count,total)

    def test_starting_coverage(self):
        for layout in zones.LAYOUTS:
            for i in range(3):
                xy = formations.place(layout,i)
                self.assertEqual(formations.clamp(xy),xy)
                self.assertEqual(zones.contains("11",*xy),layout=="zones" and i==0)
                self.assertEqual(zones.contains("40",*xy),layout=="zones" and i==2)
        with self.assertRaises(ValueError):
            formations.place("zones",3)

    def test_integer_level(self):
        item = dict(maxLevel=2, heal=[.015,.025], gearLevel=dict(heal=.035))
        self.assertAlmostEqual(zones.level_param(item,"heal",2),.025)
        self.assertAlmostEqual(zones.level_param(item,"heal",3),.035)
        with self.assertRaises(ValueError):
            zones.level_param(item,"heal",4)

    def test_rearm_clock(self):
        self.assertEqual(list(zones.pulses(600,1/60,2,0,sum([.95/60]*60))),[1,122,243,364,484])
