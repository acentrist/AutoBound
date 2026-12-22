"""Prepare or check the tracked inputs for the Python-free player."""
import argparse
import hashlib
import json
from dataclasses import asdict

from autobound.catalog.build import GAME_FILES, STEAM_ID, match_build
from autobound.core.records import digest, load, require
from autobound.policy import menus, roster_index, stage1
from autobound.watch import assemble, controls, profile
from autobound.workspace import PROJECT, source_file

RUNTIME = PROJECT / "runtime"


def asset(path):
    return dict(path=path.relative_to(PROJECT).as_posix(), sha256=digest(path))


def inputs():
    _, labels = assemble.reviewed_tables()
    source = load(roster_index.DEFAULT / roster_index.SOURCE)
    game = {key: source["game"][key] for key in GAME_FILES}
    require(match_build(dict(build=profile.BUILD, **game)).name == source["catalog"], "Wrong player catalog")
    files = [dict(name=name, **asset(source_file(name)))
             for name in (*assemble.PILOT, *assemble.PLATFORM, *assemble.CONTROLS)]
    require(len(files) == len({part["name"] for part in files}), "Duplicate player source")
    return dict(schema=1, app=STEAM_ID, build=profile.BUILD, game=game, dataHeader="SBDAT008",
                controls=profile.CONTROLS_VERSION,
                mod=profile.MOD, patch=asset(source_file(assemble.TOML)), sources=files,
                roster=asset(roster_index.DEFAULT / "roster.json"), attach=assemble.VANGUARD[0],
                labels=labels, profile=profile.adapter_profile(), deployment=asdict(stage1.FIELD),
                routes=controls.ROUTES, targets=controls.TARGET,
                destinations={k: sorted(v) for k, v in controls.DESTINATIONS.items()},
                audit=dict(cores={c.name: c.value for c in menus.Core}, manual=menus.MANUAL,
                           stand=menus.STAND_ORDER, targets=menus.TARGETS, slots=stage1.CORE_SLOTS,
                           contract=stage1.CONTRACT_COST, surcharge=stage1.X2_SURCHARGE,
                           firstStop=stage1.FIRST_STABLE_STOP, stripLength=stage1.STRIP_LENGTH))


def artifacts():
    data = (json.dumps(inputs(), ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True) + "\n").encode()
    return {RUNTIME / "inputs.json": data,
            RUNTIME / "inputs.sha256": (hashlib.sha256(data).hexdigest() + "\n").encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Update reviewed player inputs after editing Lua or policy")
    args = parser.parse_args()
    for path, data in artifacts().items():
        if args.write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        require(path.read_bytes() == data, "Regenerate the reviewed player inputs")
    print("Player inputs match the checked sources and catalog.")


if __name__ == "__main__":
    main()
