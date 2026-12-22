"""Compare reconstructed profile observations with the input driver's pure decisions."""
import gzip
import json
import os
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from autobound.policy.policy_replay import LIBRARY, Lua
from autobound.policy.roster_index import lua_value
from autobound.watch import assemble, lineup
from autobound.workspace import OUTPUT

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))
SAMPLE = OUTPUT / "stage1-27477013/experiments/practice-27477013-abf136dc33c5/raw/mods/practice.jsonl.gz"


@unittest.skipUnless(DLL.is_file(), "Requires LuaJIT")
class Reconstruction(unittest.TestCase):
    def test_actual_profile_inputs(self):
        program, _, _ = assemble.compose()
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        folder = Path(__file__).parent
        self.assertTrue(program.endswith("return true\n"))
        # Retain the historical roster function in this test VM only. The
        # Endurance policy intentionally changes Earthquake vs Overlord timing.
        hook = "-- Endurance/10_policy.lua\n"
        self.assertEqual(program.count(hook), 1)
        testable = program.replace(hook, "TestPivot=Expedition.vanguard.roster\n" + hook)
        testable = testable.removesuffix("return true\n") + "TestWatch=Watch;TestExpedition=Expedition"
        counts = Counter()
        differences = Counter()
        swaps = []
        requests = {}
        with Lua(DLL) as v, gzip.open(SAMPLE, "rt", encoding="utf8") as stream:
            v.execute("package.loaded.lovely={mod_dir=" + lua_value(root.as_posix()) + "}")
            v.execute((folder / "scene.lua").read_text(encoding="utf8"))
            v.execute(testable)
            v.execute((folder / "reconstruction.lua").read_text(encoding="utf8"))
            v.execute("verifyRetirement()")
            for line in stream:
                event = json.loads(line)
                data = event["data"]
                if event["kind"] == "plan":
                    out = v.read_json("comparePlan", data)
                    counts["plan"] += 1
                    if not out["matched"]:
                        old = data["choice"]
                        if data["input"]["wave"] in range(143, 152):
                            self.assertEqual((old["task"], out["task"]), ("support", "earthquake"))
                            self.assertEqual((old["target"], out["target"]), ("A", "W"))
                            differences["last_archer"] += 1
                        else:
                            self.assertEqual((old["task"], out["task"]), ("earthquake", "recruits"))
                            self.assertEqual((old["target"], out["target"]), ("W", "D"))
                            differences["plan"] += 1
                    continue
                if event["kind"] not in ("request", "accepted") or data["kind"] not in ("intake", "battle"):
                    continue
                if event["kind"] == "request":
                    requests[data["id"]] = data["proposal"]
                    continue
                payload = dict(request=requests.pop(data["id"]), receipt=data["receipt"])
                if data["kind"] == "intake":
                    out = v.read_json("compareIntake", payload)
                    counts[out["kind"]] += 1
                    counts["intake"] += 1
                    if group := out.get("group"):
                        counts["groups"] += 1
                        counts["changed_reserve"] += int(group["changed"])
                        counts["sixth_archer"] += int(group["reserved"])
                        counts["mixed"] += int(group["mixed"])
                        counts["lunch"] += int(group["lunch"])
                        counts["projected"] += group["count"]
                    if out["changed"]:
                        swaps.append((data["wave"], out["old"], out["removed"]))
                else:
                    out = v.read_json("compareAdmission", payload)
                    observation = payload["request"]["input"]
                    info = dict(wave=observation["wave"], roster=observation["units"], units=out["count"],
                                paid=observation["used"], gold=observation["gold"], essence=0)
                    got = dict(ids=payload["receipt"]["entryIds"], fighters=out["fighters"], lineup=out["lineup"])
                    lineup.inspect(info, got)
                    counts["battle"] += 1
                    counts["positions"] += out["count"]
                    counts["retired"] += out["retired"]
                    if not out["matched"]:
                        differences["roles"] += 1
        self.assertFalse(requests)
        self.assertEqual(counts["plan"], 151)
        self.assertEqual(counts["battle"], 151)
        self.assertEqual(counts["intake"], 2433)
        # Candidate starts overlap. These counts measure equivalence checks,
        # not the number of holds that can run in a single session.
        self.assertEqual((counts["groups"], counts["projected"]), (1313, 12878))
        self.assertEqual((counts["mixed"], counts["lunch"]), (994, 608))
        self.assertEqual(counts["sixth_archer"], 88)
        self.assertEqual(counts["changed_reserve"] - counts["sixth_archer"], 422)
        self.assertEqual(counts["retired"], 0)
        self.assertEqual(counts["replace"], 14)
        self.assertEqual(swaps, [(29, "brace", "self_destruct"), (32, "chain", "pierce")])
        self.assertEqual(counts["positions"], 1405)
        self.assertEqual((counts["insert"], counts["upgrade"], counts["convert"]), (44, 117, 2258))
        self.assertEqual(differences, {"plan": 36, "roles": 32, "last_archer": 9}, (counts, differences))
