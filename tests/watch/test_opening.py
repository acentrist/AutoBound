"""Fixed opening policy, visible controls and the deferred Originite charge."""
import itertools
import os
import unittest
from pathlib import Path

from autobound.core.luajit import LIBRARY, LuaState
from autobound.watch.controls import Screens
from autobound.watch.input_checks import confirm
from autobound.workspace import source_file

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))
PRIORITY = ("17", "15", "14", "08", "09", "02", "01")
PRICE = {k: 225 if k in PRIORITY[:3] else 120 if k in PRIORITY[3:5] else 60 for k in PRIORITY}


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Opening(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(LuaState(DLL))
        self.vm.execute("Expedition={pilot={}}")
        for key in ("00_catalog", "18_opening"):
            self.vm.execute(source_file("Menus/" + key + ".lua").read_text(encoding="utf8"))
        self.vm.execute("""
        function checkStand(x)
           local choice=Expedition.pilot.stand(x.cards,x.balance,x.state)
           return string.format("%q",choice and x.cards[choice].id or "none")
        end
        function checkFavorites(x)
           local cards={}
           for i,id in ipairs(x.keys)do cards[i]={id=id,key="f"..id}end
           local result=Expedition.pilot.favorites(cards,x.current,x.limit)
           return string.format("%q",(result[1]or "-")..","..(result[2]or "-"))
        end
        """)

    def test_all_stock_sets_at_price_boundaries(self):
        count = 0
        for n in range(1, 5):
            for keys in itertools.combinations(PRIORITY, n):
                for order in [keys, keys[::-1]]:
                    cards = [dict(id=k, cost=PRICE[k]) for k in order]
                    for balance in (0, 59, 60, 119, 120, 224, 225, 592):
                        expected = next((k for k in keys if PRICE[k] <= balance), "none")
                        actual = self.vm.read_json("checkStand", dict(cards=cards, balance=balance, state="open"))
                        self.assertEqual(actual, expected)
                        count += 1
        self.assertEqual(count, 1568)

    def test_no_purchase_when_unavailable(self):
        for state in ("sold", "carry", "closed"):
            view = dict(cards=[dict(id="17", cost=225)], balance=225, state=state)
            self.assertEqual(self.vm.read_json("checkStand", view), "none")

    def test_rate_up_slots_and_order(self):
        def pick(current, limit=2, keys=("07", "15", "04", "26")):
            return self.vm.read_json("checkFavorites", dict(current=current, limit=limit, keys=list(keys)))
        self.assertEqual(pick(["f19", "f22"]), "f26,f15")
        self.assertEqual(pick(["f15", "f26"]), "f15,f26")
        self.assertEqual(pick(["f22", "f26"]), "f15,f26")
        self.assertEqual(pick([], keys=("04", "15", "07")), "f15,f07")
        self.assertEqual(pick([], 1), "f26,-")
        self.assertEqual(pick([], 0), "-,-")


class OpeningReceipts(unittest.TestCase):
    def test_unopened_shop_and_wrong_control(self):
        screens = Screens()
        x = dict(name="shop_buy", control=dict(screen="shop", id="shop_sell2", via="target"), info=dict(pos=2))
        with self.assertRaisesRegex(ValueError, "not opened"):
            screens.request(x)
        screens.accept("shop_open", {}, {})
        self.assertEqual(screens.request(x), ["activate"])
        x["control"]["id"] = "shop_sell3"
        with self.assertRaisesRegex(ValueError, "target"):
            screens.request(x)

    def test_stand_reservation_and_profile_entry(self):
        screens = Screens()
        choice = dict(id="17", key="SanctumStone", pos=3)
        info = dict(stock=[dict(id="09", key="RiftStone", pos=2, cost=120), dict(choice, cost=225)],
                    balance=592, pos=2)
        receipt = dict(choice, balance=592, reserved=225)
        confirm("menu_stand", info, receipt)
        with self.assertRaisesRegex(ValueError, "reservation"):
            confirm("menu_stand", info, dict(receipt, reserved=226))
        screens.accept("menu_stand", info, receipt)
        screens.start(dict(stone=choice["key"], balance=367))
        with self.assertRaisesRegex(ValueError, "payment"):
            screens.start(dict(stone=choice["key"], balance=592))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            screens.accept("menu_stand", info, receipt)

    def test_wrong_picker_and_missing_favorite(self):
        screens = Screens()
        item = dict(slot=2, key="BloodlineSeal", page=3)
        screens.accept("menu_favorite_open", item, item)
        with self.assertRaisesRegex(ValueError, "picker"):
            screens.accept("menu_favorite_pick", dict(item, slot=1), item)
        screens.accept("menu_favorite_page", dict(item, next=2), dict(item, page=2))
        screens.accept("menu_favorite_pick", dict(item, page=2), item)
        with self.assertRaisesRegex(ValueError, "favorites"):
            screens.start(dict(favorites=["HammerOfFate"]))
        screens.start(dict(favorites=["HammerOfFate", "BloodlineSeal"]))

