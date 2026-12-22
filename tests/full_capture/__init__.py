"""Opt-in integration checks for a complete Stage 1 mechanics export."""
import os
import unittest
from pathlib import Path


def capture_folder():
    from autobound.catalog import query
    from autobound.core.records import digest, load, require
    from autobound.workspace import source_file

    explicit = os.getenv("AUTOBOUND_MECHANICS")
    folder = Path(explicit).resolve() if explicit else query.newest()
    require((folder / "manifest.json").is_file(), f"Missing mechanics manifest in {folder}")
    meta = load(folder / "manifest.json")
    sources = {p.name: digest(p) for p in source_file("Lab").glob("*.lua")}
    require(meta.get("lab") == sources, "Different collection scripts. Use a matching full mechanics capture.")
    require("reference" in meta.get("files", {}) and load(folder / "audit.json")["failed"] == 0,
            "Expected a complete mechanics capture with a passing audit")
    require((folder.parent / meta["catalog"] / "manifest.json").is_file(), "Missing paired build catalog")
    return folder


def suite():
    # Fail before running the ordinary release suite on an incompatible export.
    capture_folder()
    return unittest.defaultTestLoader.loadTestsFromNames([
        "tests.full_capture.verify_mechanics", "tests.full_capture.verify_database",
    ])
