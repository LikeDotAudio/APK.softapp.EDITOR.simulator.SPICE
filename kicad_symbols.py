#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
📚 Bundled KiCad symbol definitions (kicad_symbols.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

A `.kicad_sch` file carries its own copy of every symbol it places, in a
`lib_symbols` block. That is deliberate on KiCad's part: a schematic opens and
renders correctly on a machine that does not have the libraries installed.

So an exporter has to supply them. These twenty-three were harvested from the stock
KiCad libraries (symbol file format version 20241209) and are stored here rather
than read from disk at export time, because a schematic that only opens on a
machine with KiCad installed at a particular path is not a deliverable. Their
text lives beside this module in kicad_symbols.kicad_sym -- the format they came
in, licence line included -- and is read once, when this module is imported.

The ten transistors at the bottom were added for the Q, M and J element letters.
They come from Simulation_SPICE rather than Device for one reason that matters:
their pin NUMBERS are 1, 2, 3 (and 4), in SPICE node order -- 1=C 2=B 3=E for the
BJTs, 1=D 2=G 3=S for the FETs, 4=substrate/bulk. Device's own Q_NPN and Q_NMOS
number their pins "B", "C", "E" and "G", "D", "S", which would have needed a
per-symbol pin table for no gain. The exporter's rule that pin n is nodes[n-1]
therefore still holds for every symbol in this file.

Source: KiCad symbol libraries, Device.kicad_sym and Simulation_SPICE.kicad_sym.
Licence: CC-BY-SA 4.0 with the KiCad library exception -- a design using these
symbols carries no licence obligation. See kicad.org/libraries/license.

PIN_POSITIONS is the part the exporter actually computes with: symbol-local pin
coordinates, Y UP. Schematic space is Y DOWN, so placing a symbol at (x, y)
puts pin (px, py) at (x + px, y - py) before rotation. Getting that sign wrong
draws a schematic where every wire misses every pin by twice the pin length,
and KiCad reports it as a circuit with no connections rather than as an error.
"""

from typing import Dict, Tuple

SYMBOL_LIB_VERSION = "20241209"

# lib_id -> {pin number: (x, y, orientation degrees)}, symbol-local, Y up.
PIN_POSITIONS: Dict[str, Dict[str, Tuple[float, float, int]]] = {
    "Device:R": {"1": (0.0, 3.81, 270), "2": (0.0, -3.81, 90)},
    "Device:C": {"1": (0.0, 3.81, 270), "2": (0.0, -3.81, 90)},
    "Device:L": {"1": (0.0, 3.81, 270), "2": (0.0, -3.81, 90)},
    "Device:D": {"1": (-3.81, 0.0, 0), "2": (3.81, 0.0, 180)},
    "Simulation_SPICE:VSIN": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:VDC": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:VPULSE": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:VPWL": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:SWITCH": {"3": (-5.08, 5.08, 270), "4": (-5.08, -5.08, 90), "1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:TLINE": {"1": (-7.62, 0.0, 0), "2": (-5.08, -2.54, 90), "4": (5.08, -2.54, 90), "3": (7.62, 0.0, 180)},
    "Simulation_SPICE:0": {"1": (0.0, 0.0, 0)},
    "Simulation_SPICE:ISIN": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},
    "Simulation_SPICE:IDC": {"1": (0.0, 5.08, 270), "2": (0.0, -5.08, 90)},

    # Q, M and J. Pin 1/2/3 is the SPICE node order for all ten -- collector,
    # base, emitter for the BJTs; drain, gate, source for the FETs -- and pin 4
    # is the substrate on a Q card that carries one and the bulk on an M card,
    # which always does.
    "Simulation_SPICE:NPN": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
    "Simulation_SPICE:PNP": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
    "Simulation_SPICE:NPN_Substrate": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90), "4": (7.62, 0.0, 180)},
    "Simulation_SPICE:PNP_Substrate": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90), "4": (7.62, 0.0, 180)},
    "Simulation_SPICE:NMOS": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
    "Simulation_SPICE:PMOS": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
    "Simulation_SPICE:NMOS_Substrate": {"1": (2.54, 5.08, 270), "2": (-3.81, 0.0, 0), "3": (2.54, -5.08, 90), "4": (5.08, -5.08, 90)},
    "Simulation_SPICE:PMOS_Substrate": {"1": (2.54, 5.08, 270), "2": (-3.81, 0.0, 0), "3": (2.54, -5.08, 90), "4": (5.08, -5.08, 90)},
    "Simulation_SPICE:NJFET": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
    "Simulation_SPICE:PJFET": {"1": (2.54, 5.08, 270), "2": (-5.08, 0.0, 0), "3": (2.54, -5.08, 90)},
}


def _read_lib_symbols() -> Dict[str, str]:
    """Every top-level `(symbol "<lib_id>" ...)` of kicad_symbols.kicad_sym, by name.

    The file sits beside this module and indents each symbol one tab inside
    `(kicad_symbol_lib ...)`; that tab is taken off again, so each value is the
    symbol text exactly as it was harvested, with one newline either side. Lines
    starting with `#` are the file's header (KiCad's own reader skips them too).
    """
    import os  # noqa: PLC0415 -- kept out of the module's names

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kicad_symbols.kicad_sym")
    with open(path, encoding="utf-8") as fh:
        text = "".join(line for line in fh if not line.startswith("#"))
    symbols: Dict[str, str] = {}
    depth, start, in_string, i = 0, -1, False, 0
    while i < len(text):
        ch = text[i]
        if in_string:
            if ch == "\\":
                i += 1                      # an escaped character, \" included
            elif ch == '"':
                in_string = False
        elif ch == '"':
            in_string = True
        elif ch == "(":
            depth += 1
            if depth == 2 and text.startswith('(symbol "', i):
                start = i
        elif ch == ")":
            if depth == 2 and start >= 0:
                first, rest = text[start:i + 1].split("\n", 1)
                name = first[len('(symbol "'):first.index('"', len('(symbol "'))]
                rest = "\n".join(line[1:] if line.startswith("\t") else line
                                 for line in rest.split("\n"))
                symbols[name] = "\n" + first + "\n" + rest + "\n"
                start = -1
            depth -= 1
        i += 1
    return symbols


# Verbatim symbol bodies for the schematic's lib_symbols block. The outer
# symbol is renamed to its lib_id; the child unit symbols are NOT -- KiCad
# rejects a schematic whose unit names carry the library prefix.
LIB_SYMBOLS: Dict[str, str] = _read_lib_symbols()
del _read_lib_symbols
