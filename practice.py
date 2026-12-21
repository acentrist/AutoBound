"""Verify the isolated visible Stage 1 adapter, never as a campaign archive."""

import argparse
from pathlib import Path
from expedition import HERE, digest, require
from expedition_store import write
import private_study as study

OUTPUTS = ("practice.json",)
PARTS = (
    "Lab/00_setup.lua",
    "Lab/85_session_helpers.lua",
    "Expedition/20_policy.lua",
    "Expedition/22_choices.lua",
    "Expedition/24_hammer.lua",
    "Pivot/10_route.lua",
)


def config(files, *, launch=True):
    require(
        files["study"] == "practice" and files["build"] == "27477013",
        "Unknown practice build",
    )
    require(
        not ({"clock", "spec", "roster.lua"} & files.keys()),
        "Separate practice from simulations",
    )
    require(
        type(files["waves"]) is int and 0 <= files["waves"] <= 1000, "Invalid target"
    )
    require(
        type(files["steps"]) is int and 1 <= files["steps"] <= 120,
        "Invalid frame batch",
    )
    modules = {
        k
        for k in files
        if k.endswith(".lua") and k not in ("combined.lua", "observe.lua")
    }
    required = set(PARTS) | {"Practice/00_session.lua", "Practice/99_boot.lua"}
    require(
        required <= modules
        and all(n in PARTS or n.startswith("Practice/") for n in modules),
        "Unexpected practice sources",
    )
    if launch:
        require(
            modules
            == set(PARTS)
            | {
                p.relative_to(HERE).as_posix()
                for p in (HERE / "Practice").glob("*.lua")
            },
            "Inconsistent practice assembly",
        )
        for name in modules:
            require(files[name] == digest(HERE / name), "Changed practice file " + name)
        require(files["waves"] == 0, "Only title inspection is available")
    return 1


def analyze(folder):
    files, info, data = study.load_capture(folder, "practice")
    config(files, launch=False)
    require(
        (files["waves"], files["steps"]) == (data["waves"], data["steps"]),
        "Adapter settings changed",
    )
    require(data["events"][0]["kind"] == "inspect", "Missing initial inspection")
    if not files["waves"]:
        require(
            data["reason"] == "inspected" and data["updates"] == data["actions"] == 0,
            "Unexpected actions",
        )
    info.update(eligible_for_clear=False, record=data)
    write(folder / OUTPUTS[0], info)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--archive", action="store_true")
    args = parser.parse_args()
    result = analyze(args.folder)["record"]
    print(
        result["reason"],
        result.get("detail", ""),
        result["updates"],
        "updates,",
        result["actions"],
        "actions",
    )
    if args.archive:
        print(study.archive(args.folder, analyze, OUTPUTS))


if __name__ == "__main__":
    main()
