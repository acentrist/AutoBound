"""Maintain the identities of the reviewed, pre-package study archives.

Archives from the flat checkout pin the Python source as well as their input
streams and outputs. A moved analyzer can reproduce that metadata only when
both source digests equal the reviewed pair. New exports use the current hash.
"""
import json
from functools import cache

from autobound.workspace import source_file


@cache
def _migration():
    return json.loads(source_file("analyzer_migration.json").read_bytes())["files"]


def original_digest(name, current):
    """Translate only a reviewed revision of one known historical analyzer."""
    pair = _migration().get(name)
    if pair and current == pair["packaged"]:
        return pair["original"]
    return current


def same_snapshot(saved, current):
    """Check a complete manifest, including all raw and derived file hashes."""
    if current == saved:
        return True
    relocated = {k: original_digest(k, v) for k, v in current["analyzer"].items()}
    return saved == dict(current, analyzer=relocated)
