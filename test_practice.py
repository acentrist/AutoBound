"""Practice is a dedicated visible process with a one-action receipt barrier."""

import os
import unittest
from pathlib import Path
import practice
import policy_replay
from expedition import HERE, digest

DLL = Path(os.getenv("AUTOBOUND_LUA", policy_replay.LIBRARY))


class PracticeConfig(unittest.TestCase):
    def test_no_profile_or_clock_in_the_visible_adapter(self):
        files = {"study": "practice", "waves": 0, "steps": 1, "build": "27477013"}
        for path in [
            *(HERE / k for k in practice.PARTS),
            *(HERE / "Practice").glob("*.lua"),
        ]:
            files[path.relative_to(HERE).as_posix()] = digest(path)
        self.assertEqual(practice.config(files), 1)
        for update in (
            {"waves": 1001},
            {"steps": 0},
            {"spec": "hammer:947:1000"},
            {"Lab/98_journey.lua": "driver"},
            {"clock": "get:8"},
            {"build": "other"},
            {"Practice/00_session.lua": "tampered"},
        ):
            with self.assertRaises(ValueError):
                practice.config({**files, **update})


@unittest.skipUnless(DLL.is_file(), "Set AUTOBOUND_LUA to the game LuaJIT library")
class ActionBarrier(unittest.TestCase):
    def setUp(self):
        self.vm = self.enterContext(policy_replay.Lua(DLL))
        self.vm.execute(
            """
        Run={data={actions=0},step=1,wave=1}
        function json(x)return tostring(x)end
        log={}
        function Run.record(k,t)log[#log+1]={k,t}end
        """
            + (HERE / "Practice/10_receipts.lua").read_text(encoding="utf8")
        )

    def test_one_pending_until_confirmed(self):
        self.vm.execute("""
        local n=0
        local function purchase()assert(log[1][1]=="request");n=n+1;return 18 end
        Run.issue("purchase",{},purchase,function(result,age)
           if age==2 then assert(result==18);return "accepted",{balance=result}end
        end)
        assert(Run.poll() and n==1)
        assert(not pcall(Run.issue,"purchase",{},purchase))
        Run.step=3
        assert(not Run.poll() and n==1 and not Run.pending)
        assert(log[2][1]=="accepted" and log[2][2].receipt.balance==18)
        """)

    def test_timeouts_and_errors_freeze_further_spending(self):
        self.vm.execute("""
        local n=0
        local function transfer()n=n+1 end
        Run.issue("transfer",{},transfer,function()end,2)
        Run.step=3
        assert(not pcall(Run.poll) and Run.pending and log[2][1]=="unresolved")
        assert(not pcall(Run.issue,"transfer",{},transfer) and n==1)
        """)

    def test_stale_offer_and_callback_cleanup(self):
        self.vm.execute("""
        local changed=0
        local ok=Run.unchanged(42,function()return 43 end,function()changed=1 end)
        assert(not ok and changed==0)
        local p={name="original"}
        assert(not pcall(Run.bound,{{p,"name","a"},{p,"name","b"},{p,"absent",true}},function()
            assert(p.name=="b" and p.absent)
            error("cancel")
        end))
        assert(p.name=="original" and p.absent==nil)
        assert(not pcall(Run.bound,{{p,"name","changed"},{false,"bad",true}},function()end))
        assert(p.name=="original")
        """)
