"""Exercise accelerated report normalization and its leaderboard handoff."""
import unittest
from pathlib import Path

from autobound.core.luajit import LuaState
from autobound.watch import assemble
from tests.watch.test_scene import DLL


FIXTURE = """
function reportFixture()
   return {
      format=1,runId=string.rep("1",32),stage=1,seed=42,
      started=1700000000,played=1.7,lastEnd=1.7,
      result={wave=2,score=200,played=1.7,ended=1700000002},
      waves={
         {wave=1,prep=0.5,real=0.2,battle=2.0,won=true},
         {wave=2,prep=0.7,real=0.3,battle=2.5,won=false},
      },
      inputs={
         "1|0|speed|3",
         "1|0.2|pay|spin|100",
         "1|0.5|battle|D:1:n::394:209",
         "2|0.7|pay|spin|100",
         "2|1.0|spin|player",
         "2|1.2|nudge|1",
         "2|1.4|battle|D:2:n::394:209",
      },
   }
end
local leaderboard={
   submit=function(report)submitted=report;return "sent"end,
   status=function()return nil end,
}
originalSubmit=leaderboard.submit
submitted=nil
package.loaded["src.leaderboard"]=leaderboard
"""


def program(speed):
    return assemble.compose(speed=speed)[0].removesuffix("return true\n") + "_G.W=Watch"


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Ranking(unittest.TestCase):
    def prepare(self, speed):
        vm = self.enterContext(LuaState(DLL))
        vm.execute(Path(__file__).with_name("scene.lua").read_text(encoding="utf8"))
        vm.execute(FIXTURE)
        vm.execute(program(speed))
        return vm

    def test_normalized_report_matches_original_clock_totals(self):
        vm = self.prepare(100)
        vm.execute("""
            local report=reportFixture()
            local out=W.normalizeLeaderboardReport(report,{
               runId=string.rep("a",32),now=1700000100,endedAge=3,
            })
            assert(report.runId==string.rep("1",32))
            assert(out.runId==string.rep("a",32))
            assert(out.played==8.8 and out.lastEnd==8.8 and out.result.played==8.8)
            assert(out.result.ended==1700000097 and out.started==1700000088)
            assert(out.waves[1].prep==3.0 and out.waves[1].real==0.8)
            assert(out.waves[2].prep==4.1 and out.waves[2].real==0.9)
            assert(out.waves[1].battle==2.0 and out.waves[2].battle==2.5)
            assert(out.inputs[1]=="1|0|speed|3")
            assert(out.inputs[2]=="1|1.2|pay|spin|100")
            assert(out.inputs[3]=="1|3|battle|D:1:n::394:209")
            assert(out.inputs[4]=="2|3.8|pay|spin|100")
            assert(out.inputs[5]=="2|5.6|spin|player")
            assert(out.inputs[6]=="2|6.7|nudge|1")
            assert(out.inputs[7]=="2|7.9|battle|D:2:n::394:209")
        """)

    def test_accelerated_submit_mutates_the_report_for_the_caller(self):
        vm = self.prepare(100)
        vm.execute("""
            W.output=function()end
            love.run()
            assert(W.leaderboardHook)
            assert(package.loaded["src.leaderboard"].submit~=originalSubmit)
            local report=reportFixture()
            local result=package.loaded["src.leaderboard"].submit(report)
            assert(result=="sent" and submitted==report)
            assert(report.runId~=string.rep("1",32))
            assert(#report.runId==32 and report.runId:match("^[0-9a-f]+$"))
            assert(report.played==8.8 and report.lastEnd==8.8 and report.result.played==8.8)
            assert(report.result.ended-report.started==9)
            assert(report.inputs[7]=="2|7.9|battle|D:2:n::394:209")
        """)

    def test_unsupported_reports_pass_through_unchanged(self):
        vm = self.prepare(100)
        vm.execute("""
            W.output=function()end
            love.run()
            local report=reportFixture()
            report.mode="campaign"
            local before=report.runId
            package.loaded["src.leaderboard"].submit(report)
            assert(submitted==report and report.runId==before and report.played==1.7)
        """)

    def test_fast_controls_on_the_native_clock_leave_the_submit_untouched(self):
        vm = self.prepare(1)
        vm.execute("""
            W.output=function()end
            love.run()
            assert(not W.leaderboardHook)
            assert(package.loaded["src.leaderboard"].submit==originalSubmit)
        """)
