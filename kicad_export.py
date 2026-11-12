#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
🧩 KiCad export: Deck -> .kicad_sch (kicad_export.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

Device mapping -- which stock KiCad symbol draws each SPICE card, and why a card
is skipped -- and the writer that places them on a sheet, wired by labels.

Split out of kicad_io.py (ROAD-3770), which still imports and re-exports
every name here, so `from kicad_io import ...` is unchanged. Read kicad_io.py's
header for the whole story; this is one part of it.
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from kicad_sexp import SCH_VERSION, _snap, _uid, q
from kicad_symbols import LIB_SYMBOLS, PIN_POSITIONS
from spice_io import Card, Deck, is_ground

# =============================================================================
# 2. DEVICE MAPPING -- SPICE element letter <-> KiCad symbol
# =============================================================================

@dataclass
class Device:
    """
    How one SPICE element letter is drawn and simulated in KiCad.

    `sim` are the `Sim.*` properties KiCad's ngspice integration reads. The pin
    index IS the SPICE node index for every device here (pin 1 = nodes[0], and
    so on), which is why the mapping needs no per-device pin table -- both
    KiCad's `Sim.Pins` and the SPICE card list the same terminals in the same
    order for R, C, L, D, V, I, S, T, and for the transistor letters Q, M and J
    once their symbols are taken from Simulation_SPICE rather than Device. See
    the note at the top of kicad_symbols.py for why that library and not the
    other one.
    """

    lib_id: str
    n_pins: int
    reference_prefix: str
    sim: Dict[str, str] = field(default_factory=dict)
    # What goes in the symbol's Value property when the symbol name is not it.
    value_override: str = ""


def _sine_params(value: str) -> Dict[str, str]:
    """SINE(dc ampl freq [delay theta]) -> KiCad's VSIN parameter set."""
    inner = re.sub(r"(?i)^\s*(sine|sin)\s*\(|\)\s*$", "", value.strip())
    parts = re.split(r"[\s,]+", inner.strip())
    keys = ["dc", "ampl", "f", "td", "theta"]
    return {k: v for k, v in zip(keys, parts) if v}


def _pulse_params(value: str) -> Dict[str, str]:
    inner = re.sub(r"(?i)^\s*pulse\s*\(|\)\s*$", "", value.strip())
    parts = re.split(r"[\s,]+", inner.strip())
    keys = ["y1", "y2", "td", "tr", "tf", "pw", "per"]
    return {k: v for k, v in zip(keys, parts) if v}


# `.model NAME TYPE(params)` -- the type token is the only thing that says which
# way round a transistor is. It is NOT on the card: `Q1 c b e 2N3904` names a
# model and nothing else, so an exporter that does not read the models has no
# honest way to tell an NPN from a PNP.
_MODEL_LINE = re.compile(r"^\s*\.model\s+(\S+)\s+([A-Za-z]+)", re.I)


def model_types(models: Sequence[str]) -> Dict[str, str]:
    """`.model` lines -> {model name (lower): type token (upper)}."""
    out: Dict[str, str] = {}
    for line in models:
        match = _MODEL_LINE.match(line)
        if match:
            out[match.group(1).lower()] = match.group(2).upper()
    return out


# SPICE model type token -> the Simulation_SPICE symbol that draws it. ngspice
# spells the JFET types NJF/PJF and the MESFET NMF/PMF; the MOSFET and BJT
# tokens are the family names themselves.
_TRANSISTOR_SYMBOL = {
    "NPN": "NPN", "PNP": "PNP",
    "NMOS": "NMOS", "PMOS": "PMOS",
    "NJF": "NJFET", "PJF": "PJFET",
    "NJFET": "NJFET", "PJFET": "PJFET",
}

# Element letter -> which model types are legal for it. A `J1 d g s 2N3904`
# names a BJT model on a JFET card; that is a broken deck, and saying so beats
# drawing a JFET body around a BJT model.
_LETTER_TYPES = {
    "Q": ("NPN", "PNP"),
    "M": ("NMOS", "PMOS"),
    "J": ("NJF", "PJF", "NJFET", "PJFET"),
}


def _transistor(card: Card, types: Mapping[str, str]) -> Optional[Device]:
    """Q, M or J -> a symbol, or None with the reason left to the caller.

    Everything here turns on the `.model`. A three-terminal device drawn with
    the wrong polarity is not a cosmetic error -- the body diode, the arrow and
    the supply rail it implies are all backwards, and the schematic reads as a
    circuit that would not work. So an unresolved model is skipped and named,
    exactly as an XSPICE `A` card is: the deck still round-trips through the
    `.model` text, and nobody is shown a transistor that is not the one in the
    netlist.
    """
    letter = card.letter
    model = card.value.strip().split()[0] if card.value.strip() else ""
    kind = types.get(model.lower(), "")
    if not kind:
        return None
    if kind not in _LETTER_TYPES.get(letter, ()):
        return None
    name = _TRANSISTOR_SYMBOL[kind]

    # The 4th node is the substrate on a Q that carries one and the bulk on an
    # M, which always does. J has three and only three.
    if letter != "J" and len(card.nodes) >= 4:
        name += "_Substrate"
        n_pins = 4
    else:
        n_pins = 3

    # Sim.Device is the element letter itself and Sim.Model is the model name,
    # which is how KiCad's netlister re-emits `Q1 c b e 2N3904` unchanged. Pins
    # map 1:1 because these symbols number their pins in SPICE node order --
    # see the note at the top of kicad_symbols.py.
    sim = {"Sim.Device": letter,
           "Sim.Model": model,
           "Sim.Pins": " ".join(f"{i}={i}" for i in range(1, n_pins + 1))}
    return Device(f"Simulation_SPICE:{name}", n_pins, letter, sim,
                  value_override=model)


def _why_skipped(card: Card, models: Sequence[str]) -> str:
    """A skip is only useful if it says what to do about it.

    "no KiCad symbol for a 'Q' card" was true of every Q card before this
    engine drew them and is now true of almost none, so it would send a reader
    looking for the wrong thing. There are three distinct reasons a transistor
    does not draw, and each has a different fix.
    """
    letter = card.letter
    if letter not in _LETTER_TYPES:
        if letter == "A":
            # XSPICE. An A card's terminals are whatever its code model
            # declares, so its shape cannot be known from the deck alone -- the
            # .model names a code model whose port list lives in ngspice, not
            # in this file. It stays skipped on purpose.
            return "XSPICE 'A' cards have no fixed shape - the port list is the "\
                   "code model's, not the card's"
        return f"no KiCad symbol for a '{letter}' card"

    model = card.value.strip().split()[0] if card.value.strip() else ""
    if not model:
        return f"'{letter}' card names no model, so its polarity is unknown"
    kind = model_types(models).get(model.lower(), "")
    if not kind:
        return (f"no .model for '{model}' in this deck, so a '{letter}' card's "
                f"polarity is unknown")
    return (f".model {model} is {kind}, which is not a type a '{letter}' card "
            f"can name")


def device_for(card: Card, models: Sequence[str] = ()) -> Optional[Device]:
    """
    Pick the KiCad symbol for a card, or None if this engine will not draw it.

    Returning None is a real answer: an XSPICE block has no honest rendering
    here, and drawing it as a resistor would put a lie in the schematic.
    `deck_to_kicad_sch` reports the skipped cards instead, and `_why_skipped`
    turns the None into a sentence saying which of the reasons applied.

    `models` is the deck's `.model` lines. Q, M and J need them -- their
    polarity is in the model, not on the card -- and every other letter ignores
    the argument, which is why it defaults to empty.
    """
    letter, value = card.letter, card.value.strip()

    if letter in _LETTER_TYPES:
        return _transistor(card, model_types(models))

    if letter == "R":
        return Device("Device:R", 2, "R")
    if letter == "C":
        return Device("Device:C", 2, "C")
    if letter == "L":
        return Device("Device:L", 2, "L")
    if letter == "D":
        return Device("Device:D", 2, "D")

    if letter in "VI":
        prefix, family = ("V", "V") if letter == "V" else ("I", "I")
        upper = value.upper()
        if upper.startswith("SIN"):
            params = _sine_params(value)
            return Device(f"Simulation_SPICE:{family}SIN", 2, prefix,
                          {"Sim.Device": prefix, "Sim.Type": "SIN",
                           "Sim.Params": " ".join(f"{k}={v}" for k, v in params.items()),
                           "Sim.Pins": "1=+ 2=-"})
        if upper.startswith("PULSE"):
            params = _pulse_params(value)
            return Device(f"Simulation_SPICE:{family}PULSE", 2, prefix,
                          {"Sim.Device": prefix, "Sim.Type": "PULSE",
                           "Sim.Params": " ".join(f"{k}={v}" for k, v in params.items()),
                           "Sim.Pins": "1=+ 2=-"})
        if upper.startswith("PWL"):
            inner = re.sub(r"(?i)^\s*pwl\s*\(|\)\s*$", "", value).strip()
            return Device(f"Simulation_SPICE:{family}PWL", 2, prefix,
                          {"Sim.Device": prefix, "Sim.Type": "PWL",
                           "Sim.Params": f"pwl=\"{inner}\"", "Sim.Pins": "1=+ 2=-"})
        # KiCad's DC source takes its magnitude from the Value property, not
        # from Sim.Params -- leave Value as the symbol name and the netlist
        # says "DC VDC".
        return Device(f"Simulation_SPICE:{family}DC", 2, prefix,
                      {"Sim.Device": prefix, "Sim.Type": "DC", "Sim.Pins": "1=+ 2=-"},
                      value_override=re.sub(r"(?i)\bdc\b", "", value).strip() or "0")

    if letter == "S":
        # Raw SPICE rather than KiCad's SW template. The template describes a
        # switch with thr/ron parameters; our crosspoints name a .model
        # (MatrixSW) with Ron, Roff, Vt AND Vh, and Roff is the entire point --
        # it is what buys isolation. Raw passes the card through unchanged.
        #
        # `Sim.Device=SPICE` with NO `Sim.Type`: adding Sim.Type="RAWSPICE"
        # makes KiCad emit the card correctly but still report "no simulation
        # model definition found" and exit non-zero, which turns a good export
        # into a failing build step.
        return Device("Simulation_SPICE:SWITCH", 4, "S",
                      {"Sim.Device": "SPICE", "Sim.Pins": "1=1 2=2 3=3 4=4",
                       "Sim.Params": value})
    if letter == "T":
        # Also raw. KiCad's TLINE device is real, but its netlister rewrites T
        # into an LTRA `O` card with r/l/g/c derived from Z0 and TD. That is
        # the same physics -- l = Z0*TD, c = TD/Z0 -- and it round-trips as a
        # different element, so a deck that went out as T comes back as O and
        # no longer diffs against the file it came from.
        return Device("Simulation_SPICE:TLINE", 4, "T",
                      {"Sim.Device": "SPICE", "Sim.Pins": "1=1 2=2 3=3 4=4",
                       "Sim.Params": value})
    return None


# =============================================================================
# 3. EXPORT: Deck -> .kicad_sch
# =============================================================================

COL_PITCH = 38.1          # mm between element columns (30 grid units)
ROW_PITCH = 33.02         # mm between element rows   (26 grid units)
STUB = 3.81               # mm of wire between a pin and its label
MARGIN = 25.4


@dataclass
class KicadExport:
    text: str
    placed: int
    skipped: List[Tuple[str, str]] = field(default_factory=list)   # (ref, why)
    warnings: List[str] = field(default_factory=list)


def _ranks(deck: Deck) -> Dict[str, int]:
    """
    Column index per card: breadth-first distance from the sources.

    Signal flows left to right and a card sits one column right of whatever
    drives it. This is the same reasoning as the DXF rank layout -- a circular
    or purely sequential placement of a routing plant is unreadable the moment
    there is more than one path through it.
    """
    nets = deck.nets()
    rank: Dict[str, int] = {}
    frontier = [c for c in deck.cards if c.letter == "V"] or deck.cards[:1]
    for card in frontier:
        rank[card.ref] = 0
    visited = {c.ref for c in frontier}
    while frontier:
        following: List[Card] = []
        for card in frontier:
            for node in card.nodes:
                if is_ground(node):
                    continue
                for other, _ in nets.get(node, []):
                    if other.ref in visited:
                        continue
                    visited.add(other.ref)
                    rank[other.ref] = rank[card.ref] + 1
                    following.append(other)
        frontier = following
    for card in deck.cards:                      # anything unreachable, far right
        rank.setdefault(card.ref, max(rank.values(), default=0) + 1)
    return rank


def _pin_xy(origin: Tuple[float, float], local: Tuple[float, float, int],
            rotation: int) -> Tuple[float, float, int]:
    """
    Symbol-local pin (Y up) -> sheet coordinates (Y down), after rotation.

    The returned angle is the pin's OUTWARD direction -- the way a wire leaves
    it. In the library the stored angle points from the connection end back
    into the body, so the wire direction is that plus 180.
    """
    px, py, angle = local
    theta = math.radians(rotation)
    rx = px * math.cos(theta) - py * math.sin(theta)
    ry = px * math.sin(theta) + py * math.cos(theta)
    return (origin[0] + rx, origin[1] - ry, (angle + 180 + rotation) % 360)


def _step(angle: int, distance: float) -> Tuple[float, float]:
    """Move `distance` in schematic space along an outward pin angle."""
    theta = math.radians(angle)
    return (distance * math.cos(theta), -distance * math.sin(theta))


def deck_to_kicad_sch(deck: Deck, project: str = "apk_spice",
                      flatten: bool = True) -> KicadExport:
    """
    Render a Deck as a KiCad 9 schematic.

    `flatten=True` expands subcircuit calls first. A schematic cannot show the
    inside of an `X` card, so a 30x30 matrix drawn unflattened is three boxes
    and no information; flattened it is every crosspoint, which is large but
    true. Set False to keep the calls as unresolved placeholders.
    """
    if flatten and deck.subckts:
        deck = deck.flatten()

    rank = _ranks(deck)
    by_column: Dict[int, List[Card]] = {}
    for card in deck.cards:
        by_column.setdefault(rank[card.ref], []).append(card)

    body: List[str] = []
    used_lib_ids: List[str] = []
    skipped: List[Tuple[str, str]] = []
    warnings: List[str] = []
    ground_index = 0
    placed = 0
    max_x = max_y = 0.0

    for column in sorted(by_column):
        for row, card in enumerate(by_column[column]):
            device = device_for(card, deck.models)
            if device is None:
                skipped.append((card.ref, _why_skipped(card, deck.models)))
                continue
            if len(card.nodes) < device.n_pins:
                skipped.append((card.ref, f"expected {device.n_pins} nodes, "
                                          f"card has {len(card.nodes)}"))
                continue

            origin = (_snap(MARGIN + column * COL_PITCH),
                      _snap(MARGIN + row * ROW_PITCH))
            max_x, max_y = max(max_x, origin[0]), max(max_y, origin[1])
            if device.lib_id not in used_lib_ids:
                used_lib_ids.append(device.lib_id)

            ref = card.emit_ref()
            body.append(_symbol_block(card, device, ref, origin))
            placed += 1

            pins = PIN_POSITIONS[device.lib_id]
            for index in range(device.n_pins):
                number = str(index + 1)
                if number not in pins:
                    warnings.append(f"{ref}: symbol has no pin {number}")
                    continue
                node = card.nodes[index]
                px, py, angle = _pin_xy(origin, pins[number], 0)
                dx, dy = _step(angle, STUB)
                end = (_snap(px + dx), _snap(py + dy))
                body.append(_wire(( px, py), end, _uid("wire", ref, number)))
                if is_ground(node):
                    ground_index += 1
                    body.append(_ground_block(end, angle, ground_index))
                    if "Simulation_SPICE:0" not in used_lib_ids:
                        used_lib_ids.append("Simulation_SPICE:0")
                else:
                    body.append(_label(node, end, angle, _uid("label", ref, number)))
                max_x, max_y = max(max_x, end[0]), max(max_y, end[1])

    # Models, analyses and the .control block ride along as schematic text.
    # KiCad's simulator picks up text items that begin with a dot, so a deck
    # exported this way keeps its analysis when it is opened in KiCad.
    directives = list(deck.models) + list(deck.directives)
    if deck.control:
        directives.append(".control")
        directives += deck.control
        directives.append(".endc")
    if directives:
        text_y = _snap(MARGIN + (max(by_column) + 1) * COL_PITCH * 0 + max_y + ROW_PITCH)
        body.append(_text_block("\n".join(directives), (MARGIN, text_y),
                                _uid("directives", deck.title)))
        max_y = text_y + 6 * len(directives)

    header = _sheet_header(deck, used_lib_ids, project,
                           (max_x + MARGIN * 2, max_y + MARGIN * 2))
    footer = ("\t(sheet_instances\n\t\t(path \"/\"\n\t\t\t(page \"1\")\n\t\t)\n\t)\n)\n")
    return KicadExport(header + "".join(body) + footer, placed, skipped, warnings)


def _sheet_header(deck: Deck, lib_ids: Sequence[str], project: str,
                  extent: Tuple[float, float]) -> str:
    width, height = max(extent[0], 210.0), max(extent[1], 148.0)
    out = [f"(kicad_sch\n\t(version {SCH_VERSION})\n\t(generator \"apk_spice_engine\")\n"
           f"\t(generator_version \"9.0\")\n\t(uuid {q(_uid('sheet', deck.title))})\n"
           f"\t(paper \"User\" {width:.2f} {height:.2f})\n"]
    out.append("\t(title_block\n")
    out.append(f"\t\t(title {q(deck.title)})\n")
    if deck.source_file:
        out.append(f"\t\t(comment 1 {q('from ' + os.path.basename(deck.source_file))})\n")
    out.append(f"\t\t(comment 2 {q('generated by APK spice_engine kicad_io.py')})\n")
    out.append("\t)\n")
    out.append("\t(lib_symbols\n")
    for lib_id in lib_ids:
        indented = "\n".join("\t\t" + line for line in LIB_SYMBOLS[lib_id].splitlines())
        out.append(indented + "\n")
    out.append("\t)\n")
    return "".join(out)


def _symbol_block(card: Card, device: Device, ref: str,
                  origin: Tuple[float, float]) -> str:
    value = (device.value_override or
             (card.value if device.lib_id.startswith("Device:")
              else device.lib_id.split(":")[1]))
    uid = _uid("symbol", ref)
    out = [f"\t(symbol\n\t\t(lib_id {q(device.lib_id)})\n"
           f"\t\t(at {origin[0]:.2f} {origin[1]:.2f} 0)\n\t\t(unit 1)\n"
           f"\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n"
           f"\t\t(dnp no)\n\t\t(uuid {q(uid)})\n"]
    props = [("Reference", ref, -7.62), ("Value", value, 7.62)]
    for name, text, offset in props:
        out.append(f"\t\t(property {q(name)} {q(text)}\n"
                   f"\t\t\t(at {origin[0] + offset:.2f} {origin[1]:.2f} 90)\n"
                   f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n"
                   f"\t\t\t)\n\t\t)\n")
    # Hidden bookkeeping: the exact SPICE card, so an importer that cannot read
    # the Sim.* properties can still recover the element verbatim.
    hidden = dict(device.sim)
    hidden["APK.Card"] = card.to_spice()
    if card.comment:
        hidden["APK.Comment"] = card.comment
    for name, text in hidden.items():
        out.append(f"\t\t(property {q(name)} {q(text)}\n"
                   f"\t\t\t(at {origin[0]:.2f} {origin[1]:.2f} 0)\n"
                   f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n"
                   f"\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n")
    out.append(f"\t\t(instances\n\t\t\t(project \"\"\n\t\t\t\t(path \"/\"\n"
               f"\t\t\t\t\t(reference {q(ref)})\n\t\t\t\t\t(unit 1)\n"
               f"\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n")
    return "".join(out)


def _wire(start: Tuple[float, float], end: Tuple[float, float], uid: str) -> str:
    return (f"\t(wire\n\t\t(pts\n\t\t\t(xy {start[0]:.2f} {start[1]:.2f}) "
            f"(xy {end[0]:.2f} {end[1]:.2f})\n\t\t)\n"
            f"\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n"
            f"\t\t(uuid {q(uid)})\n\t)\n")


def _label(name: str, at: Tuple[float, float], angle: int, uid: str) -> str:
    # A label's own rotation is the direction it reads; 0 and 180 both read
    # left-to-right, so only the justification differs.
    rotation = 0 if angle in (0, 180) else 90
    justify = "right" if angle == 180 else "left"
    return (f"\t(label {q(name)}\n\t\t(at {at[0]:.2f} {at[1]:.2f} {rotation})\n"
            f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n"
            f"\t\t\t(justify {justify} bottom)\n\t\t)\n\t\t(uuid {q(uid)})\n\t)\n")


def _ground_block(at: Tuple[float, float], angle: int, index: int) -> str:
    uid = _uid("gnd", str(index))
    rotation = {0: 270, 90: 180, 180: 90, 270: 0}.get(angle % 360, 0)
    return (f"\t(symbol\n\t\t(lib_id \"Simulation_SPICE:0\")\n"
            f"\t\t(at {at[0]:.2f} {at[1]:.2f} {rotation})\n\t\t(unit 1)\n"
            f"\t\t(exclude_from_sim no)\n\t\t(in_bom yes)\n\t\t(on_board yes)\n"
            f"\t\t(dnp no)\n\t\t(uuid {q(uid)})\n"
            f"\t\t(property \"Reference\" {q('#GND' + str(index).zfill(3))}\n"
            f"\t\t\t(at {at[0]:.2f} {at[1]:.2f} 0)\n"
            f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n"
            f"\t\t\t\t(hide yes)\n\t\t\t)\n\t\t)\n"
            f"\t\t(property \"Value\" \"0\"\n"
            f"\t\t\t(at {at[0]:.2f} {at[1] + 2.54:.2f} 0)\n"
            f"\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n"
            f"\t\t\t)\n\t\t)\n"
            f"\t\t(instances\n\t\t\t(project \"\"\n\t\t\t\t(path \"/\"\n"
            f"\t\t\t\t\t(reference {q('#GND' + str(index).zfill(3))})\n\t\t\t\t\t(unit 1)\n"
            f"\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n")


def _text_block(text: str, at: Tuple[float, float], uid: str) -> str:
    return (f"\t(text {q(text)}\n\t\t(exclude_from_sim no)\n"
            f"\t\t(at {at[0]:.2f} {at[1]:.2f} 0)\n"
            f"\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n"
            f"\t\t\t(justify left top)\n\t\t)\n\t\t(uuid {q(uid)})\n\t)\n")


def write_kicad_sch(deck: Deck, path: str, **kwargs) -> KicadExport:
    result = deck_to_kicad_sch(deck, **kwargs)
    with open(path, "w") as fh:
        fh.write(result.text)
    return result
