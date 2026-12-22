"""Keep input targets distinct even at a repeated front-line position."""
from dataclasses import asdict
from itertools import combinations, permutations
import os
from pathlib import Path
import unittest

from autobound.core.luajit import LIBRARY, LuaState, lua_value
from autobound.policy.stage1 import FIELD
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Spacing(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute("Expedition={pilot={},deployment=" + lua_value(asdict(FIELD)) + "}")
        self.vm.execute(source_file("Formation/10_spacing.lua").read_text(encoding="utf8"))
        self.vm.execute("""
        function arrange(xs)
           local result=Expedition.pilot.spread(xs)
           local tab={}
           for i,t in ipairs(result)do
              tab[i]=("[%d,%d,%d]"):format(t.id,t.x,t.y)
           end
           return "["..table.concat(tab,",").."]"
        end""")

    def points(self, rows):
        xs = [dict(id=i, role=k, x=x, y=y) for i, k, x, y in rows]
        result = self.vm.read_json("arrange", xs)
        self.assertEqual([v[0] for v in result], [x["id"] for x in xs])
        for (_, x, y), orig in zip(result, xs):
            self.assertTrue(234 <= x <= 394 and 174 <= y <= 244)
            self.assertLessEqual((x-orig["x"])**2 + (y-orig["y"])**2, 225)
        for (_, x, y), (_, a, b) in combinations(result, 2):
            self.assertGreaterEqual((x-a)**2 + (y-b)**2, 18**2)
        return sorted(result)

    def test_unobstructed_positions_stay_put(self):
        self.assertEqual(self.points([(5, "carry", 394, 209), (1, "guard", 234, 174)]),
                         [[1, 234, 174], [5, 394, 209]])

    def test_hammer_collision(self):
        rows = [(6, "seal", 390, 176), (4, "spare", 390, 209),
                (9, "carry", 373, 209), (8, "spare", 390, 176)]
        expected = self.points(rows)
        for perm in permutations(rows):
            self.assertEqual(self.points(perm), expected)
        with self.assertRaisesRegex(ValueError, "Invalid formation owner"):
            self.points(rows + [rows[0]])
        with self.assertRaisesRegex(ValueError, "deployment area"):
            self.points([(1, "carry", 395, 208)])

    def test_full_control_line(self):
        rows = [(32, "seraph", 362, 209), (41, "carry", 380, 209)]
        rows.extend((159+i, "support", 357-40*(i//3), 176+33*(i%3)) for i in range(6))
        rows.extend((200+i, "follower", 390, y) for i, y in enumerate((210, 176, 242, 195)))
        result = self.points(rows)
        self.assertEqual(result, self.points(rows[::-1]))
        self.assertTrue(min(x for i, x, _ in result if i >= 200) > result[1][1] > result[0][1])
