"""Build isolated journal fixtures for the historical receipt and workflow tests."""
from pathlib import Path

from autobound.core.luajit import lua_value
from autobound.core.records import require
from autobound.watch import assemble
from autobound.watch.checkpoints import slot_literal
from autobound.watch.controls import ROUTES
from autobound.watch.profile import BUILD, CONTROLS_VERSION
from autobound.workspace import source_file

FIXTURES = Path(__file__).with_name("replay")


def platform():
    yield "Watch/00_context.lua", source_file("Watch/00_context.lua")
    for path in sorted(FIXTURES.glob("*.lua")):
        yield path.name, path
    for name in ("Watch/02_events.lua", "Watch/04_input.lua", "Watch/05_pointer.lua"):
        yield name, source_file(name)


def compose(waves=0, *, inspect=False, pointer=True, continuation=None):
    options = dict(waves=waves, inspect=inspect, trace=inspect, build=BUILD,
                   pointer=pointer and not inspect, controls=CONTROLS_VERSION, absorption="individual")
    setup = []
    if continuation is not None:
        require(not inspect, "Cannot inspect and resume together")
        options["resume"] = continuation["ref"]
        data = continuation["data"]
        setup = ["Watch.privateSlot=" + slot_literal(data["slot"]),
                 "Watch.expectedField=" + lua_value(data["state"])]
    sources = [(name, source_file(name)) for name in assemble.PILOT]
    sources.extend(platform())
    sources.extend((name, source_file(name)) for name in assemble.CONTROLS)
    return assemble.program(options, sources, ROUTES, setup)
