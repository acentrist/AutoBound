"""Compose the screen adapter for one session."""
from __future__ import annotations

import re
from dataclasses import asdict
from pathlib import Path

from autobound.catalog.build import GAME_FILES, STEAM_ID, match_build
from autobound.core.luajit import LuaState, lua_value
from autobound.core.records import digest, load, require, write
from autobound.policy import roster_index
from autobound.policy.finite_choices import check_orders
from autobound.policy.menus import MENU_FILES, check_menus
from autobound.policy.program import BASE_POLICY, LONG_POLICY, PRIORITIES, VANGUARD
from autobound.policy.stage1 import FIELD
from autobound.watch.controls import ROUTES
from autobound.watch.profile import BUILD, CONTROLS_VERSION, MOD, adapter_profile
from autobound.workspace import source_file

TOML = "Watch/lovely.toml"
PILOT = (*BASE_POLICY, "Pivot/10_route.lua", *VANGUARD, PRIORITIES, *LONG_POLICY, *MENU_FILES,
         "Menus/18_opening.lua", "Formation/10_spacing.lua", "Intake/05_roster.lua", "Intake/10_prism.lua",
         "Intake/15_specialists.lua", "Intake/20_roles.lua")
PLATFORM = ("Watch/00_context.lua", "Watch/01_session.lua", "Watch/02_events.lua", "Watch/04_input.lua",
            "Watch/05_pointer.lua", "Watch/07_resume.lua", "Watch/08_manual.lua")
PLAYER_ROUTES = {name: route for name, route in ROUTES.items() if name not in ("absorb_lock", "menu_confirm")}
CONTROLS = (
    "Watch/10_title.lua", "Watch/20_field.lua", "Watch/30_menus.lua",
    "Watch/35_preparation.lua", "Watch/40_spins.lua", "Watch/42_nudge.lua",
    "Watch/45_protection.lua", "Watch/46_classes.lua", "Watch/47_drag.lua",
    "Watch/48_separate.lua", "Watch/50_roster.lua", "Watch/60_turn.lua", "Watch/80_clock.lua",
    "Watch/85_ranking.lua", "Watch/90_loop.lua",
)
DEFAULT_GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Slotbound")


def labels(data, awakenings, imprints):
    """Keep the console in English independently of the active UI locale."""
    result = {group: {key: d["name_en"] for key, d in data[source].items()}
              for group, source in (("core", "cores"), ("item", "items_stage1"), ("stone", "stones"))}
    result["awakening"] = {key: d["english"] for key, d in awakenings["awakenings"].items()}
    result["imprint"] = imprints
    return result


def installed(game):
    """Match the Steam ID and every executable input before preparing a launch."""
    acf = game.parents[1] / f"appmanifest_{STEAM_ID}.acf"
    text = acf.read_text(encoding="utf8")
    for key, expected in (("appid", str(STEAM_ID)), ("installdir", "Slotbound"), ("buildid", BUILD)):
        require(re.search(rf'"{key}"\s+"{expected}"', text, re.I), f"Unreviewed Slotbound {key}")
    files = {name: digest(game / name) for name in GAME_FILES}
    match_build(dict(build=BUILD, **files))
    return files


def reviewed_tables():
    book, imprints = roster_index.load_field_guide()
    awakenings = check_orders(book)
    menus = check_menus()
    require(str(book["build"]) == BUILD, "Wrong roster build")
    # A saved final form carries its own subclass key, not the earlier promotion choice.
    source = load(roster_index.DEFAULT / roster_index.SOURCE)
    owners = roster_index.catalog(source)["awakening_owners"]
    final_classes = {owners[uid]["key"]: uid for uid in book["owners"]}
    require(len(final_classes) == len(book["owners"]), "Ambiguous final class key")
    return book, labels(menus, awakenings, imprints), final_classes


def compose(waves=0, *, speed=None, resume=False, skip_stand=False):
    require(type(waves) is int and 0 <= waves <= 9999, "Invalid wave horizon")
    # Omitted speed selects fast controls on the game clock. An explicit
    # speed of 1 keeps the legacy Normal (visible cursor) option.
    fast = speed != 1
    if speed is None:
        speed = 1
    require(type(speed) is int and 1 <= speed <= 1000, "Invalid speed target")
    require(all(type(x) is bool for x in (resume, skip_stand)), "Invalid player settings")
    options = dict(waves=waves, build=BUILD, speed=speed, fast=fast, resume=resume,
                   skipStand=skip_stand, controls=CONTROLS_VERSION, absorption="individual")
    sources = ((name, source_file(name)) for name in (*PILOT, *PLATFORM, *CONTROLS))
    return program(options, sources, PLAYER_ROUTES)


def program(options, sources, routes, setup=()):
    book, names, final_classes = reviewed_tables()
    text = ["local Expedition={}", "Expedition.deployment=" + lua_value(asdict(FIELD)),
            "local Watch=" + lua_value(options), "Watch.profile=" + lua_value(adapter_profile()),
            "Watch.routes=" + lua_value(routes), "Watch.labels=" + lua_value(names),
            "Watch.finalClasses=" + lua_value(final_classes), *setup]
    parts = {}
    for name, source in sources:
        if name == VANGUARD[0]:
            text.append("Expedition.book=" + lua_value(book))
        parts[name] = digest(source)
        body = source.read_text(encoding="utf8")
        text.extend(("-- " + name, body))
    text.append("return true\n")
    return "\n".join(text), options, parts


def assemble(game, folder, waves=0, *, speed=None, resume=False, skip_stand=False):
    """Validate all artifacts and compile the full chunk without running it."""
    game = Path(game).resolve(strict=True)
    files = installed(game)
    program, settings, pieces = compose(waves, speed=speed, resume=resume, skip_stand=skip_stand)
    with LuaState(game / "lua51.dll") as vm:
        vm.execute("function checkWatch(s) assert(loadstring(s,'@watch.lua')) end")
        vm.call("checkWatch", program)
    folder = Path(folder).resolve()
    require(not folder.is_relative_to(game), "Use a separate run folder")
    folder.mkdir(parents=True, exist_ok=False)
    target = folder / "mods" / MOD
    target.mkdir(parents=True)
    source = target / "watch.lua"
    patch = target / "lovely.toml"
    source.write_text(program, encoding="utf8", newline="\n")
    patch.write_bytes(source_file(TOML).read_bytes())
    manifest = dict(schema=1, mode="watch", catalog=BUILD, game=files, options=settings, files=pieces,
                    program=digest(source), patch=digest(patch))
    write(folder / "manifest.json", manifest)
    return manifest
