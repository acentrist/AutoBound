"""Checked LuaJIT state and literal encoding shared by runtime and offline tools."""
from __future__ import annotations

import ctypes as ct
import json
import math
from pathlib import Path

from autobound.core.records import digest, load, require
from autobound.workspace import PROJECT

LIBRARY = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Slotbound\lua51.dll")
LUA_GLOBALSINDEX = -10002  # Lua 5.1 pseudo-index


def numeric(x):
    return isinstance(x, (float, int)) and not isinstance(x, bool) and math.isfinite(x)


def lua_value(x):
    """Compile only JSON values to Lua literals. Encode every non-printable UTF-8 byte."""
    if x is None:
        return "nil"
    if isinstance(x, bool):
        return "true" if x else "false"
    if numeric(x):
        return str(x)
    if isinstance(x, str):
        return '"' + "".join(chr(c) if 32 <= c < 127 and c not in (34, 92) else f"\\{c:03}"
                            for c in x.encode("utf-8")) + '"'
    if isinstance(x, list):
        return "{" + ",".join(lua_value(y) for y in x) + "}"
    if isinstance(x, dict) and all(isinstance(k, str) for k in x):
        return "{" + ",".join("[" + lua_value(k) + "]=" + lua_value(v) for k, v in sorted(x.items())) + "}"
    raise ValueError("Unsupported Lua literal")


class LuaState:
    """A separate LuaJIT state. Data is pushed as values and never parsed as Lua."""

    def __init__(self, library=LIBRARY):
        path = Path(library).resolve(strict=True)
        known = {load(x)["files"]["lua51.dll"] for x in (PROJECT / "output").glob("build-*/manifest.json")}
        require(digest(path) in known, "LuaJIT version unknown to this checkout")
        d = self.dll = ct.CDLL(str(path))
        p, i, s, size = ct.c_void_p, ct.c_int, ct.c_char_p, ct.c_size_t
        for name, restype, argtypes in (
            ("luaL_newstate", p, ()), ("luaL_openlibs", None, (p,)), ("lua_close", None, (p,)),
            ("lua_settop", None, (p, i)), ("lua_tolstring", s, (p, i, ct.POINTER(size))),
            ("lua_pushnil", None, (p,)), ("lua_pushboolean", None, (p, i)),
            ("lua_pushnumber", None, (p, ct.c_double)), ("lua_pushlstring", None, (p, s, size)),
            ("lua_createtable", None, (p, i, i)), ("lua_settable", None, (p, i)),
            ("lua_rawseti", None, (p, i, i)), ("lua_checkstack", i, (p, i)),
            ("lua_getfield", None, (p, i, s)), ("lua_pcall", i, (p, i, i, i)),
            ("luaL_loadbuffer", i, (p, s, size, s)),
        ):
            f = getattr(d, name)
            f.argtypes = argtypes
            f.restype = restype
        self.state = d.luaL_newstate()
        if not self.state:
            raise MemoryError("Cannot initialize LuaJIT")
        d.luaL_openlibs(self.state)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.state:
            self.dll.lua_close(self.state)
            self.state = None

    def value(self, data):
        d, l = self.dll, self.state
        if data is None:
            d.lua_pushnil(l)
        elif isinstance(data, bool):
            d.lua_pushboolean(l, data)
        elif isinstance(data, (float, int)):
            d.lua_pushnumber(l, data)
        elif isinstance(data, str):
            raw = data.encode("utf-8")
            d.lua_pushlstring(l, raw, len(raw))
        elif isinstance(data, list):
            if not d.lua_checkstack(l, 4):
                raise MemoryError("Lua stack")
            d.lua_createtable(l, len(data), 0)
            for i, child in enumerate(data, 1):
                self.value(child)
                d.lua_rawseti(l, -2, i)
        elif isinstance(data, dict):
            if not d.lua_checkstack(l, 4):
                raise MemoryError("Lua stack")
            d.lua_createtable(l, 0, len(data))
            for k, v in data.items():
                self.value(k)
                self.value(v)
                d.lua_settable(l, -3)
        else:
            raise TypeError(type(data))

    def status(self, n):
        if n:
            msg = self.dll.lua_tolstring(self.state, -1, None) or b"Lua returned no detail"
            self.dll.lua_settop(self.state, 0)
            raise ValueError(msg.decode("utf8", errors="replace"))

    def execute(self, text, name=b"@policy.lua"):
        raw = text.encode("utf8")
        self.status(self.dll.luaL_loadbuffer(self.state, raw, len(raw), name))
        self.status(self.dll.lua_pcall(self.state, 0, 0, 0))

    def call(self, name, data):
        self.dll.lua_getfield(self.state, LUA_GLOBALSINDEX, name.encode("ascii"))
        self.value(data)
        self.status(self.dll.lua_pcall(self.state, 1, 0, 0))

    def read_json(self, name, data):
        """Collect a single JSON result without giving the policy filesystem access to the input."""
        self.dll.lua_getfield(self.state, LUA_GLOBALSINDEX, name.encode("ascii"))
        self.value(data)
        self.status(self.dll.lua_pcall(self.state, 1, 1, 0))
        try:
            raw = self.dll.lua_tolstring(self.state, -1, None)
            require(raw is not None, "Missing Lua result")
            return json.loads(raw)
        finally:
            self.dll.lua_settop(self.state, 0)
