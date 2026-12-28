"""Resolve the stable names stored in capture manifests against this checkout.

A name in a journal is a lookup key. It must match a local source file.
Relocating the checkout does not affect journal identity.
"""
from functools import cache
from pathlib import Path
from types import MappingProxyType

PROJECT = Path(__file__).resolve().parents[1]
OUTPUT = PROJECT / "output"
LUA = PROJECT / "lua"


@cache
def _index():
    files = {}
    groups = {}

    def register(key, path):
        if key in files:
            raise ValueError("Ambiguous source name " + key)
        if not path.resolve().is_relative_to(PROJECT):
            raise ValueError("Source outside checkout " + key)
        files[key] = path

    for folder in ("sql", "config", "autobound"):
        for path in sorted((PROJECT / folder).rglob("*")):
            if path.is_file() and path.suffix in {".sql", ".json", ".py"} and not path.name.startswith("__"):
                register(path.name, path)
    for path in sorted(LUA.glob("*/*/*")):
        if path.is_file() and path.suffix in {".lua", ".patch", ".toml", ".json"}:
            group = path.parent.name
            register(group + "/" + path.name, path)
            groups.setdefault(group, set()).add(path.parent)
    # Only unsplit groups have a physical directory. lua_group() orders
    # modules by logical name when policy and simulator files share a group.
    for group, dirs in groups.items():
        if len(dirs) == 1:
            register(group, next(iter(dirs)))
    return MappingProxyType(files)


def source_file(name: str) -> Path:
    """Resolve an exact local source name. Unknown and relative paths fail closed."""
    try:
        return _index()[name]
    except KeyError:
        raise ValueError(f"Unknown source {name!r}") from None


def logical_name(path: Path) -> str:
    """Recover the group and filename of a checked Lua source."""
    key = path.parent.name + "/" + path.name
    if source_file(key) != path:
        raise ValueError(f"Unexpected source path {path}")
    return key


def lua_group(name: str) -> tuple[str, ...]:
    """Logical order also covers groups split across policy and simulation."""
    names = tuple(sorted(key for key in _index() if key.startswith(name + "/") and key.endswith(".lua")))
    if not names:
        raise ValueError(f"No Lua sources in {name}")
    return names
