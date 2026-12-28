"""Build one study in a fresh staging directory, preserving the measured source bytes."""
from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

from autobound.checks.expedition_preflight import expected_boot
from autobound.core.luajit import lua_value
from autobound.core.records import load, require
from autobound.policy.program import policy_layers
from autobound.policy.roster_index import load_book
from autobound.studies import counterplay, openingcase, practice, relaycase
from autobound.workspace import logical_name, lua_group, source_file

FIXTURES = {"openingcase": openingcase, "relaycase": relaycase, "counterplay": counterplay}
INSTRUMENTED = {"expedition", "sprint", *FIXTURES}
GROUPS = {
    "openings": "Opening", "tactics": "Tactics", "gatekeeper": "Gatekeeper", "upgrades": "Upgrades",
    "tempo": "Tempo", "effects": "Effects", "synergy": "Synergy", "pauses": "Pauses",
    "pulses": "Pulses", "scaling": "Scaling",
}
PRACTICE_PREFIXES = {
    "Lab/00_setup.lua": (b"local function area()", b"\nlocal Expedition={}"),
    "Lab/85_session_helpers.lua": (b"local function privateHandler", b""),
    "Expedition/24_hammer.lua": (b"function H.play(", b"end\n"),
}


def declaration(name: str, **settings: int | str) -> bytes:
    """Emit the compact local table used by the scheduled programs."""
    # Schedule fields are validated numeric options, policy names or clock specifications.
    fields = ",".join(f"{key}={value!r}" for key, value in settings.items())
    return f"local {name}={{{fields}}}".encode("ascii")


def patched_lab(stage: Path) -> dict[str, Path]:
    """Apply the two simulation hooks only to copies outside the source tree."""
    folder = stage / "driver"
    changed = {}
    for name in ("Lab/98_journey.lua", "Lab/98_series.lua"):
        copy = folder / name
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(source_file(name).read_bytes())
        changed[name] = copy
    subprocess.run(
        ["git", "-c", "core.autocrlf=false", "apply", "--no-index", "--whitespace=error",
         *(f"--include={name}" for name in changed), source_file("Expedition/journey.patch")],
        cwd=folder, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(stage)}, check=True,
    )
    for name, copy in changed.items():
        require(copy.read_bytes() != source_file(name).read_bytes(), f"Expedition hooks missing in {name}")
    return changed


class Collector:
    """Track the original hash of each component and the final assembled program."""

    def __init__(self, stage: Path, files: dict):
        self.stage = stage
        self.files = files
        self.catalog = stage / "mods/Catalog"

    def read(self, name, *, path=None, key=None):
        data = (path or source_file(name)).read_bytes()
        key = key or name
        require(key not in self.files, f"Repeated capture source {key}")
        self.files[key] = hashlib.sha256(data).hexdigest()
        return data

    def generated(self, filename, field, data):
        content = f"Expedition.{field}={lua_value(data)}\n".encode()
        (self.stage / filename).write_bytes(content)
        return content

    def policy(self, name):
        if name == "roster.lua":
            self.generated(name, "book", load_book())
            return self.read(name, path=self.stage / name)
        return self.read(name)

    def practice_program(self):
        """Keep the UI adapter isolated from the simulation clock and synthetic profile."""
        f = self.files
        sections = [declaration("Run", waves=f["waves"], steps=f["steps"], policy=f["policy"])]
        for key in practice.decisions(f["policy"]):
            code = self.policy(key)
            if key in PRACTICE_PREFIXES:
                marker, suffix = PRACTICE_PREFIXES[key]
                require(code.count(marker) == 1, f"Practice boundary changed in {key}")
                code = code.partition(marker)[0] + suffix
            sections.append(code)
        guard = self.read("Practice/00_before.lua")
        sections.extend(self.read(k) for k in lua_group("Practice") if k != "Practice/00_before.lua")
        return guard + b"\n", sections

    def expedition(self, study, spec, overlay):
        yield declaration("Expedition", spec=spec, battleLimit=self.files["battle_limit"])
        modules = lua_group("Expedition")
        require(modules[-1] == "Expedition/99_expedition.lua", "Incomplete expedition")
        for name in modules:
            code = self.read(name)
            if overlay == "endurance" and name == modules[-1]:
                limit = b"cfg.waves<=1000"
                require(code.count(limit) == 1, "Expedition horizon guard changed")
                code = code.replace(limit, b"cfg.waves<=Expedition.horizon")
            yield code
        if overlay:
            for name in policy_layers(overlay, simulation=True):
                yield self.policy(name)
        if study in FIXTURES:
            fixture = FIXTURES[study]
            data = load(fixture.SOURCE)
            fixture.verify_supply(data)
            yield self.generated("supply.lua", "sample", data)
            self.read(logical_name(fixture.SOURCE))
            yield self.read("Succession/10_fixture.lua")
            if study == "counterplay":
                yield self.read("Strategy/00_setup.lua")
                yield self.read("Strategy/50_checkpoints.lua")
            yield self.read(fixture.SOURCE.parent.name + "/90_cases.lua")
        if study == "sprint":
            yield declaration("Tempo", clock=self.files["clock"])
            for name in ("Tempo/00_rates.lua", "Tempo/05_native.lua", "Sprint/clock.lua"):
                yield self.read(name)

    def strategy(self, study):
        if study == "atlas":
            yield b"do local forms,roster=assert(suites.branches),assert(suites.roster)"
            yield b"suites={atlas=function()return {branches=forms(),picker=roster()}end} end"
            return
        if study == "materials":
            yield b"suites={golden_delivery=assert(suites.golden_delivery),hammer_time=assert(suites.hammer_time)}"
            return
        common = lua_group("Strategy")
        require(common[0] == "Strategy/00_setup.lua", "Missing strategy setup")
        extra = () if study == "strategy" else lua_group(GROUPS[study])
        if study == "tempo":
            yield declaration("Tempo", spec=self.files["spec"], wave=self.files["wave"],
                              limit=self.files["battle_limit"])
        if study == "scaling":
            # Save both admission checks before Strategy replaces the suite registry.
            yield b"local scalingReaders={stages=assert(suites.awakening_parameters),gates=assert(suites.awakening_gate)}"
        if study in ("synergy", "pulses", "scaling"):
            common = (common[0], "Effects/10_contact.lua")
        elif study in ("effects", "pauses"):
            common = common[:1]
        elif study == "tactics":
            require(extra[0] == "Tactics/00_reuse.lua", "Missing tactics setup")
            yield self.read(extra[0])
            extra = extra[1:]
        for name in (*common, *extra):
            yield self.read(name)

    def lab(self, study, spec, overlay):
        modules = lua_group("Lab")
        require(modules[0] == "Lab/00_setup.lua" and modules[-1] == "Lab/99_run.lua", "Incomplete Lab")
        changes = {}
        if study in INSTRUMENTED:
            self.read("Expedition/journey.patch")
            changes = patched_lab(self.stage)
        for name in modules[:-1]:
            yield self.read(name, path=changes.get(name))
        if study in INSTRUMENTED:
            yield from self.expedition(study, spec, overlay)
        elif study != "mechanics":
            yield from self.strategy(study)
        yield self.read(modules[-1])

    def assemble(self, study, spec, overlay):
        self.catalog.mkdir(parents=True)
        manifest = self.read("Catalog/lovely.toml", key="lovely.toml")
        observer = self.read("Catalog/observe.lua", key="observe.lua")
        if study != "practice":
            guard = self.read("Practice/00_before.lua", key="boot_guard")
            require(b"'''" not in guard, "Unexpected boot guard template")
            manifest = expected_boot(self.files)
            # Catalog studies also record the original template used for comparisons.
            key = "lovely.toml" if "study" in self.files else "staged_lovely"
            self.files[key] = hashlib.sha256(manifest).hexdigest()
        (self.catalog / "lovely.toml").write_bytes(manifest)
        if study != "catalog":
            require(observer.count(b"pcall(collect)") == 1, "Catalog entry point changed")
            observer = observer.replace(b"pcall(collect)", b"pcall(function() collect(); runLab() end)")
            if study == "practice":
                prefix, parts = self.practice_program()
            else:
                prefix, parts = b"", self.lab(study, spec, overlay)
            observer = prefix + b"local function runLab()\n" + b"\n".join(parts) + b"\nend\n" + observer
            self.files["combined.lua"] = hashlib.sha256(observer).hexdigest()
        (self.catalog / "observe.lua").write_bytes(observer)
