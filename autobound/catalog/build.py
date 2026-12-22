"""Require the matching Steam build and normalize live tables before a run."""
from autobound.core.records import parse_line, require
from autobound.workspace import PROJECT

STEAM_ID = 4459590
GAME_FILES = ("Slotbound.dat", "Slotbound.exe", "love.dll", "lua51.dll")


def match_build(files):
    """Find the reviewed Stage 1 catalog without opening unrelated tables."""
    for path in (PROJECT / "output").glob(f"build-{files['build']}-*"):
        manifest = parse_line((path / "manifest.json").read_text(encoding="utf-8"))
        if all(files[k] == manifest["files"].get(k) for k in GAME_FILES):
            require(manifest["app_id"] == STEAM_ID and manifest["stage"] == 1 and
                    str(manifest["steam_build"]) == str(files["build"]), "Unexpected game catalog")
            return path
    raise ValueError("No matching game catalog. Run Capture.ps1 to refresh the build first.")


def catalog_for(files, source=None):
    """Require a known build and reconcile the live export with its labeled catalog."""
    path = match_build(files)
    if source is not None:
        from autobound.catalog import analyze

        live = analyze.normalize(*analyze.parse(source))
        for k, table in live.items():
            stored = parse_line((path / (k + ".json")).read_text(encoding="utf-8"))
            if k == "module_tables":
                # The runtime packs one named parameter into this secondary index.
                # Preserve the exact export and check every named array in awakenings.
                for obj in (stored, table):
                    obj["src.game.awakening"].pop("valuesV10", None)
            require(table == stored, "Catalog drift in " + k + ". Refresh the game data.")
        return {k: v for k, v in live.items() if k != "module_tables"}
    return {k: parse_line((path / (k + ".json")).read_text(encoding="utf-8"))
            for k in ("cores", "items_stage1", "constants", "signature_queries", "stones",
                      "quests", "awakening_owners", "hosts")}
