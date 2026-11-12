#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
🧩 KiCad schematic reader/writer (kicad_io.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

Puts a KiCad schematic on both ends of the SPICE engine.

    .kicad_sch  --->  Deck  --->  ngspice / limits / DXF        "spice the KiCad"
    Deck        --->  .kicad_sch                                "draw the SPICE"

Why this is not just a file format exercise: a plant drawing and a plant
simulation that are maintained separately drift, and the drift is invisible
until someone builds the drawing and measures the simulation. One file, two
readers, and the drawing IS the netlist.

Export
------
Every card is placed as a real symbol from the stock KiCad libraries, with the
`Sim.*` properties KiCad's own ngspice integration reads -- so the exported
schematic simulates *inside KiCad* as well as through this engine. Connections
are made with local labels on pin stubs rather than routed wires. That is a
deliberate choice: label connectivity is exactly as valid as a drawn wire to
every KiCad tool, and auto-routing a matrix produces a drawing nobody can read
anyway.

Import
------
Two routes, in order:

  1. `kicad-cli sch export netlist --format spice`. KiCad's own exporter, so
     its answer is by definition the right one. Used when kicad-cli is on PATH.
  2. A pure-Python geometric reader. Parses the S-expression, then unions
     coincident points -- pin ends, wire ends, junctions, labels, power symbols
     -- into nets. No kicad-cli, no KiCad install.

Route 2 exists because a build machine with no KiCad on it should still be able
to read a schematic out of the repository. Its known gaps are named in
`KicadImport.warnings` rather than silently producing a smaller circuit:
buses, hierarchical sheets and no-connect flags are not resolved.

Geometry note that costs an afternoon if you get it wrong: symbol-space Y is UP,
schematic-space Y is DOWN. A pin at local (0, 3.81) on a symbol placed at
(x, y) lands at (x, y - 3.81). Get the sign backwards and every stub misses
every pin by 7.62 mm; KiCad then reports a circuit with no connections, which
looks like a netlist problem and is not one.
"""

from __future__ import annotations

import math  # noqa: F401
import os  # noqa: F401
import re  # noqa: F401
import shutil  # noqa: F401
import subprocess  # noqa: F401
import tempfile  # noqa: F401
import uuid as _uuid  # noqa: F401
from dataclasses import dataclass, field  # noqa: F401
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple  # noqa: F401

from kicad_symbols import LIB_SYMBOLS, PIN_POSITIONS, SYMBOL_LIB_VERSION  # noqa: F401
from spice_io import Card, Deck, is_ground, parse_netlist  # noqa: F401

# The reader and the writer live in their own modules since ROAD-3770; every
# name they define is imported back here, so `from kicad_io import ...` and
# `kicad_io.<name>` reach exactly what they always did. The imports above are
# kept for the same reason: they were this module's names too.
from kicad_sexp import (  # noqa: F401 -- re-exported: kicad_io is the module callers import
    SCH_VERSION,
    GRID,
    _NS,
    _uid,
    _snap,
    _TOKEN,
    sexp_parse,
    _unescape,
    _escape,
    q,
    sexp_find,
    sexp_first,
)
from kicad_export import (  # noqa: F401 -- re-exported: kicad_io is the module callers import
    Device,
    _sine_params,
    _pulse_params,
    _MODEL_LINE,
    model_types,
    _TRANSISTOR_SYMBOL,
    _LETTER_TYPES,
    _transistor,
    _why_skipped,
    device_for,
    COL_PITCH,
    ROW_PITCH,
    STUB,
    MARGIN,
    KicadExport,
    _ranks,
    _pin_xy,
    _step,
    deck_to_kicad_sch,
    _sheet_header,
    _symbol_block,
    _wire,
    _label,
    _ground_block,
    _text_block,
    write_kicad_sch,
)
from kicad_import import (  # noqa: F401 -- re-exported: kicad_io is the module callers import
    KICAD_CLI,
    KicadImport,
    kicad_sch_to_deck,
    _import_via_cli,
    _strip_sheet_paths,
    _Union,
    _round_point,
    _on_segment,
    _lib_pins,
    _props,
    _place_pin,
    _POWER_GROUND_VALUES,
    _import_geometric,
    _title_of,
    _control_lines,
    _card_from_symbol,
    _pin_order,
    _value_from_properties,
    read_kicad_sch,
)


if __name__ == "__main__":  # pragma: no cover
    import sys
    for arg in sys.argv[1:]:
        if arg.endswith(".kicad_sch"):
            result = kicad_sch_to_deck(arg)
            print(f"{arg} [{result.route}]")
            print("  " + result.deck.summary())
            for warning in result.warnings:
                print(f"  ! {warning}")
        else:
            deck = parse_netlist(open(arg).read(), source_file=arg)
            out = arg.rsplit(".", 1)[0] + ".kicad_sch"
            export = write_kicad_sch(deck, out)
            print(f"{out}: {export.placed} symbols placed, "
                  f"{len(export.skipped)} skipped")
