"""Create a player archive with the same checks and Lua as a source launch."""
import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

from autobound.core.records import digest, load, require
from autobound.policy import finite_choices, menus, roster_index
from autobound.watch import assemble
from autobound.workspace import OUTPUT, PROJECT, source_file


def inputs():
    """Only the launcher, its dependencies and the reviewed decision data."""
    for name in ("AutoBound.cmd", "Resume.cmd", "ab.py", "scripts/Watch.ps1", "scripts/Workspace.ps1"):
        yield PROJECT / name
    code = PROJECT / "autobound"
    for group, modules in {
        "": "__init__ __main__ cli workspace",
        "core": "__init__ records validation",
        "policy": "__init__ menus finite_choices policy_replay roster_index",
        "catalog": "__init__ analyze build evidence lookup measure query",
        "campaign": "__init__ battle_clock expedition expedition_ledger expedition_store",
        "watch": ("__init__ assemble checkpoints controls dispatch hold_checks input_checks lineup "
                  "performance receipts watch"),
        # The roster compiler shares the measurement parser's rule modules.
        "mechanics": "__init__ rules verification",
        "mechanics/combat": ("__init__ auras encounters equipment formations poison relay screens support "
                             "timing triggers trios wave_events zones"),
        "mechanics/economy": "__init__ assembled budget core_path offers sessions stones transactions",
        "mechanics/journey": "__init__ journey road streams",
        "mechanics/roster": "__init__ allocation awakening donors growth interactions progression rarity responses traits",
        "mechanics/slots": "__init__ awards comeback delivery draws forecast jackpot seal settlement spin_path study wheel",
    }.items():
        for module in modules.split():
            yield code / group / (module + ".py")
    for name in (*assemble.PILOT, *assemble.PLATFORM, *assemble.CONTROLS, assemble.TOML):
        yield source_file(name)
    folder = roster_index.DEFAULT
    yield folder / roster_index.SOURCE
    yield folder / "roster.json"
    yield menus.EXPORT
    catalog = OUTPUT / load(folder / roster_index.SOURCE)["catalog"]
    require(catalog.parent == OUTPUT and catalog.name.startswith(f"build-{assemble.BUILD}-"), "Unexpected catalog")
    tables = (set(roster_index.TABLES) | set(finite_choices.REFERENCE) | set(menus.SCOPE)
              | {"manifest", "quests"}) - {"weights"}
    for name in tables:
        yield catalog / (name + ".json")


def pack(destination):
    require(destination.suffix.lower() == ".zip", "Use a .zip file")
    program, _, _ = assemble.compose()
    files = {}
    for path in (PROJECT / "docs/Player.md", *inputs()):
        name = "README.md" if path.name == "Player.md" else path.relative_to(PROJECT).as_posix()
        require(path.resolve(strict=True) == path and name not in files, "Unexpected player input " + name)
        files[name] = path.read_bytes()
    require(len({name.casefold() for name in files}) == len(files), "Ambiguous player path")
    metadata = dict(build=assemble.BUILD, program=hashlib.sha256(program.encode()).hexdigest(),
                    files={name: hashlib.sha256(data).hexdigest() for name, data in files.items()})
    files["WatchPackage.json"] = (json.dumps(metadata, sort_keys=True, indent=2) + "\n").encode()
    contents = io.BytesIO()
    with zipfile.ZipFile(contents, "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo("AutoBound/" + name), data, compress_type=zipfile.ZIP_DEFLATED)
    with destination.open("xb") as out:
        out.write(contents.getbuffer())
    return dict(path=str(destination), build=assemble.BUILD, files=len(files),
                bytes=destination.stat().st_size, sha256=digest(destination))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new .zip file in an existing directory")
    print(json.dumps(pack(parser.parse_args().output), indent=2))


if __name__ == "__main__":
    main()
