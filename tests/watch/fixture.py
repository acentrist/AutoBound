"""Run the shipped normal player in a deterministic LuaJIT scene."""
import os
from functools import cache
from pathlib import Path

from autobound.core.luajit import LIBRARY
from autobound.watch import assemble
from autobound.workspace import OUTPUT

DLL = Path(os.getenv("AUTOBOUND_LUA", LIBRARY))
FIXTURES = Path(__file__).parent
SAMPLE = OUTPUT / "stage1-27477013/experiments/practice-27477013-abf136dc33c5/raw/mods/practice.jsonl.gz"


@cache
def source(name):
    return (FIXTURES / name).read_text(encoding="utf8")


@cache
def program(waves=0):
    chunk, _, _ = assemble.compose(waves=waves, normal=True)
    body, marker, tail = chunk.rpartition("return true\n")
    assert marker and not tail
    return body + "TestWatch=Watch;TestExpedition=Expedition\n"


def start(vm, *, waves=0, setup=""):
    """Install the scene before the player and observe its events in memory."""
    vm.execute(source("scene.lua"))
    if setup:
        vm.execute(setup)
    vm.execute(program(waves) + source("trace.lua"))
    return dict(build=assemble.BUILD, waves=waves)
