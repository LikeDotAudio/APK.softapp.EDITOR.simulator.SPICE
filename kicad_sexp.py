#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
🧩 KiCad S-expressions and the shared constants (kicad_sexp.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

The grammar both directions read and write -- parse, quote, find -- plus what the
reader and the writer share: the schematic format version, the 1.27 mm grid and
the stable UUID namespace.

Split out of kicad_io.py (ROAD-3770), which still imports and re-exports
every name here, so `from kicad_io import ...` is unchanged. Read kicad_io.py's
header for the whole story; this is one part of it.
"""

from __future__ import annotations

import re
import uuid as _uuid
from typing import Any, List, Optional, Sequence



SCH_VERSION = "20250114"          # KiCad 9 schematic file format
GRID = 1.27                       # mm; everything must land on this or KiCad nudges it

# A stable namespace, so re-exporting the same deck yields the same UUIDs and the
# file does not churn in git on every run.
_NS = _uuid.UUID("6f1c0b2a-1d3e-4c5b-9a77-5f0e2d8b41c9")


def _uid(*parts: str) -> str:
    return str(_uuid.uuid5(_NS, "/".join(parts)))


def _snap(value: float) -> float:
    return round(value / GRID) * GRID


# =============================================================================
# 1. S-EXPRESSIONS
# =============================================================================
# KiCad files are S-expressions with quoted strings and no comments. That is a
# small enough grammar to read exactly rather than approximately, which matters:
# a regex over a schematic will eventually match a net named "wire".

_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+')


def sexp_parse(text: str) -> List[Any]:
    """Parse an S-expression document into nested lists. Strings keep their quotes off."""
    stack: List[List[Any]] = [[]]
    for match in _TOKEN.finditer(text):
        token = match.group(0)
        if token == "(":
            node: List[Any] = []
            stack[-1].append(node)
            stack.append(node)
        elif token == ")":
            if len(stack) == 1:
                raise ValueError("unbalanced ')' in S-expression")
            stack.pop()
        elif token.startswith('"'):
            stack[-1].append(_unescape(token[1:-1]))
        else:
            stack[-1].append(token)
    if len(stack) != 1:
        raise ValueError("unbalanced '(' in S-expression")
    return stack[0]


def _unescape(text: str) -> str:
    return text.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def q(text: str) -> str:
    """Quote a value for emission into a KiCad file."""
    return '"' + _escape(str(text)) + '"'


def sexp_find(node: Sequence[Any], head: str) -> List[List[Any]]:
    """Direct children whose first atom is `head`."""
    return [child for child in node
            if isinstance(child, list) and child and child[0] == head]


def sexp_first(node: Sequence[Any], head: str) -> Optional[List[Any]]:
    found = sexp_find(node, head)
    return found[0] if found else None
