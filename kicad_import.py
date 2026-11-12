#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
🧩 KiCad import: .kicad_sch -> Deck (kicad_import.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

Two routes, in order: kicad-cli's own SPICE netlist when it is on PATH, then the
geometric reader -- wires, labels, junctions and pins resolved into nets here,
cards rebuilt from each symbol's properties and values.

Split out of kicad_io.py (ROAD-3770), which still imports and re-exports
every name here, so `from kicad_io import ...` is unchanged. Read kicad_io.py's
header for the whole story; this is one part of it.
"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from kicad_sexp import sexp_find, sexp_first, sexp_parse
from spice_io import Card, Deck, parse_netlist

KICAD_CLI = os.environ.get("KICAD_CLI", "kicad-cli")

# =============================================================================
# 4. IMPORT: .kicad_sch -> Deck
# =============================================================================

@dataclass
class KicadImport:
    deck: Deck
    route: str                                   # "kicad-cli" or "geometric"
    warnings: List[str] = field(default_factory=list)


def kicad_sch_to_deck(path: str, prefer_cli: bool = True) -> KicadImport:
    """
    Read a KiCad schematic as a Deck.

    kicad-cli first, because KiCad's own netlister is the definition of what a
    schematic means -- buses, hierarchical sheets, power symbols, the lot. The
    geometric reader is the fallback for a machine with no KiCad on it, and it
    says what it could not resolve rather than returning a smaller circuit and
    calling it the answer.
    """
    if prefer_cli and shutil.which(KICAD_CLI):
        try:
            return _import_via_cli(path)
        except Exception as exc:                 # noqa: BLE001 - fall back, don't fail
            result = _import_geometric(path)
            result.warnings.insert(0, f"kicad-cli failed ({exc}); used the geometric reader")
            return result
    result = _import_geometric(path)
    if prefer_cli:
        result.warnings.insert(0, f"{KICAD_CLI} not on PATH; used the geometric reader")
    return result


def _import_via_cli(path: str) -> KicadImport:
    with tempfile.TemporaryDirectory(prefix="apk_kicad_") as tmp:
        out = os.path.join(tmp, "netlist.cir")
        proc = subprocess.run(
            [KICAD_CLI, "sch", "export", "netlist", "--format", "spice", "-o", out, path],
            capture_output=True, text=True)
        if proc.returncode != 0 or not os.path.exists(out):
            raise RuntimeError((proc.stderr or proc.stdout).strip() or
                               f"exit {proc.returncode}")
        with open(out) as fh:
            text = fh.read()
    warnings = [line for line in (proc.stderr or "").splitlines() if line.strip()]
    deck = parse_netlist(text, source_file=path)
    _strip_sheet_paths(deck)
    # KiCad writes ".title <name>" as a directive; the Deck's title is line 1.
    for directive in list(deck.directives):
        if directive.lower().startswith(".title"):
            deck.directives.remove(directive)
            deck.title = directive.split(None, 1)[1] if " " in directive else deck.title
    return KicadImport(deck, "kicad-cli", warnings)


def _strip_sheet_paths(deck: Deck) -> None:
    """
    KiCad prefixes every net with its sheet path: `mon2_in` comes back as
    `/mon2_in`. Harmless to ngspice, fatal to a diff against the deck you
    exported, so it is normalised away on the way in.
    """
    for card in deck.cards:
        card.nodes = tuple(n[1:] if n.startswith("/") and len(n) > 1 else n
                           for n in card.nodes)


# ---- the geometric reader ----------------------------------------------------

class _Union:
    """Disjoint sets over hashable keys. Nets are equivalence classes of points."""

    def __init__(self) -> None:
        self.parent: Dict[Any, Any] = {}

    def find(self, key: Any) -> Any:
        self.parent.setdefault(key, key)
        while self.parent[key] != key:
            self.parent[key] = self.parent[self.parent[key]]
            key = self.parent[key]
        return key

    def union(self, a: Any, b: Any) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def _round_point(x: float, y: float) -> Tuple[float, float]:
    """Coordinates are compared after rounding: 50.8 and 50.800001 are one node."""
    return (round(float(x), 3), round(float(y), 3))


def _on_segment(point: Tuple[float, float], a: Tuple[float, float],
                b: Tuple[float, float], tol: float = 0.01) -> bool:
    """Does `point` lie on segment a-b? KiCad connects a pin anywhere along a wire."""
    (px, py), (ax, ay), (bx, by) = point, a, b
    cross = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    if abs(cross) > tol:
        return False
    dot = (px - ax) * (bx - ax) + (py - ay) * (by - ay)
    length_sq = (bx - ax) ** 2 + (by - ay) ** 2
    return -tol <= dot <= length_sq + tol


def _lib_pins(root: Sequence[Any]) -> Dict[str, Dict[str, Tuple[float, float, int]]]:
    """
    Pin geometry for every symbol the schematic embeds.

    Read from the file rather than from the bundled table, so a schematic drawn
    with symbols this engine has never seen still imports.
    """
    out: Dict[str, Dict[str, Tuple[float, float, int]]] = {}
    lib = sexp_first(root, "lib_symbols")
    if lib is None:
        return out
    for symbol in sexp_find(lib, "symbol"):
        lib_id = symbol[1]
        pins: Dict[str, Tuple[float, float, int]] = {}
        for unit in sexp_find(symbol, "symbol"):
            for pin in sexp_find(unit, "pin"):
                at = sexp_first(pin, "at")
                number = sexp_first(pin, "number")
                if at and number:
                    pins[str(number[1])] = (float(at[1]), float(at[2]),
                                            int(float(at[3])) if len(at) > 3 else 0)
        out[lib_id] = pins
    return out


def _props(symbol: Sequence[Any]) -> Dict[str, str]:
    return {p[1]: p[2] for p in sexp_find(symbol, "property") if len(p) > 2}


def _place_pin(local: Tuple[float, float, int], origin: Tuple[float, float],
               rotation: float, mirror: str) -> Tuple[float, float]:
    """
    Symbol-local pin -> sheet coordinates.

    Order matters and is KiCad's: mirror in symbol space, then rotate, then
    translate with the Y flip into schematic space.
    """
    px, py, _ = local
    if mirror == "y":
        px = -px
    elif mirror == "x":
        py = -py
    theta = math.radians(rotation)
    rx = px * math.cos(theta) - py * math.sin(theta)
    ry = px * math.sin(theta) + py * math.cos(theta)
    return _round_point(origin[0] + rx, origin[1] - ry)


_POWER_GROUND_VALUES = {"0", "GND", "GNDA", "GNDD", "AGND", "DGND", "VSS", "EARTH"}


def _import_geometric(path: str) -> KicadImport:
    """
    Read a schematic without KiCad: parse it, then union coincident geometry.

    A net in KiCad is not a declared object -- it is whatever happens to touch.
    So the reader builds the same equivalence: pin ends, wire ends, points along
    a wire, junctions, labels and power symbols that share a coordinate are one
    net. Naming follows: a label on the net names it, a power symbol names it,
    otherwise it gets N$<n> and stays anonymous, exactly as KiCad would.
    """
    text = open(path).read()
    document = sexp_parse(text)
    if not document or document[0][0] != "kicad_sch":
        raise ValueError(f"{path} is not a KiCad schematic")
    root = document[0]

    warnings: List[str] = []
    if sexp_find(root, "sheet"):
        warnings.append("hierarchical sheets are not descended into; "
                        "only this sheet's circuit was read")
    if sexp_find(root, "bus") or sexp_find(root, "bus_entry"):
        warnings.append("buses are not expanded; nets carried on a bus are missing")

    union = _Union()
    wires: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
    for wire in sexp_find(root, "wire"):
        pts = sexp_first(wire, "pts")
        coords = [_round_point(p[1], p[2]) for p in sexp_find(pts or [], "xy")]
        for start, end in zip(coords, coords[1:]):
            wires.append((start, end))
            union.union(start, end)

    named: Dict[Tuple[float, float], str] = {}
    for head in ("label", "global_label", "hierarchical_label"):
        for item in sexp_find(root, head):
            at = sexp_first(item, "at")
            if at:
                named[_round_point(at[1], at[2])] = item[1]

    pins_by_lib = _lib_pins(root)
    symbols: List[Tuple[Dict[str, str], str, Dict[str, Tuple[float, float]]]] = []

    for symbol in sexp_find(root, "symbol"):
        lib_id_node = sexp_first(symbol, "lib_id")
        at = sexp_first(symbol, "at")
        if lib_id_node is None or at is None:
            continue
        lib_id = lib_id_node[1]
        origin = (float(at[1]), float(at[2]))
        rotation = float(at[3]) if len(at) > 3 else 0.0
        mirror_node = sexp_first(symbol, "mirror")
        mirror = mirror_node[1] if mirror_node else ""
        properties = _props(symbol)

        pins = pins_by_lib.get(lib_id)
        if pins is None:
            warnings.append(f"{properties.get('Reference', lib_id)}: "
                            f"symbol {lib_id} is not in this file's lib_symbols")
            continue

        placed = {number: _place_pin(local, origin, rotation, mirror)
                  for number, local in pins.items()}
        for point in placed.values():
            union.find(point)
        symbols.append((properties, lib_id, placed))

        # A power symbol both joins and names its net.
        reference = properties.get("Reference", "")
        if reference.startswith("#") and placed:
            value = properties.get("Value", "")
            point = next(iter(placed.values()))
            named.setdefault(point, "0" if value.upper() in _POWER_GROUND_VALUES else value)

    # Anything sitting on a wire joins that wire, not only at its endpoints.
    interesting = set(union.parent) | set(named)
    for point in list(interesting):
        for start, end in wires:
            if _on_segment(point, start, end):
                union.union(point, start)

    # Name every equivalence class.
    net_name: Dict[Any, str] = {}
    for point, label in named.items():
        net_name.setdefault(union.find(point), label)
    anonymous = 0
    for point in list(union.parent):
        root_key = union.find(point)
        if root_key not in net_name:
            anonymous += 1
            net_name[root_key] = f"N${anonymous:03d}"

    deck = Deck(title=_title_of(root) or os.path.basename(path), source_file=path)
    for properties, lib_id, placed in symbols:
        if properties.get("Reference", "").startswith("#"):
            continue                                     # power symbol, not an element
        card = _card_from_symbol(properties, lib_id, placed, net_name, union, warnings)
        if card is not None:
            deck.cards.append(card)

    # Text items beginning with a dot are SPICE directives -- that is the same
    # rule KiCad's own simulator uses, so a deck exported by this module comes
    # back with its models and analysis intact.
    for item in sexp_find(root, "text"):
        for line in str(item[1]).splitlines():
            line = line.strip()
            if not line.startswith("."):
                continue
            if line.lower().startswith(".model"):
                deck.models.append(line)
            elif line.lower().startswith(".control"):
                pass
            elif line.lower().startswith(".endc"):
                pass
            else:
                deck.directives.append(line)
        deck.control += _control_lines(str(item[1]))

    return KicadImport(deck, "geometric", warnings)


def _title_of(root: Sequence[Any]) -> str:
    block = sexp_first(root, "title_block")
    title = sexp_first(block or [], "title")
    return title[1] if title and len(title) > 1 else ""


def _control_lines(text: str) -> List[str]:
    inside, out = False, []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith(".control"):
            inside = True
            continue
        if stripped.lower().startswith(".endc"):
            inside = False
            continue
        if inside and stripped:
            out.append(stripped)
    return out


def _card_from_symbol(properties: Dict[str, str], lib_id: str,
                      placed: Dict[str, Tuple[float, float]],
                      net_name: Dict[Any, str], union: _Union,
                      warnings: List[str]) -> Optional[Card]:
    """
    One placed symbol -> one SPICE card.

    Nodes come from the geometry, never from the stored `APK.Card` string: if
    someone moved a wire in KiCad, the geometry is right and the stored card is
    stale. The stored card is used only for the value when there is nothing
    else to go on.
    """
    reference = properties.get("Reference", "")
    if not reference:
        return None

    device = properties.get("Sim.Device", "").upper()
    letter = device[0] if device and device != "SPICE" else reference[0].upper()
    if device == "SPICE":
        letter = reference[0].upper()

    order = _pin_order(properties, placed)
    nodes = tuple(net_name.get(union.find(placed[number]), "?") for number in order)

    value = _value_from_properties(properties, lib_id)
    if not value:
        stored = properties.get("APK.Card", "")
        if stored:
            parts = stored.split(";")[0].split()
            value = " ".join(parts[1 + len(nodes):])
        if not value:
            warnings.append(f"{reference}: no value or simulation model found")

    return Card(ref=reference, nodes=nodes, value=value,
                comment=properties.get("APK.Comment", ""),
                letter_override=letter)


def _pin_order(properties: Dict[str, str],
               placed: Dict[str, Tuple[float, float]]) -> List[str]:
    """
    The order the symbol's pins appear on the SPICE card.

    `Sim.Pins` maps symbol pin number -> model terminal ("1=+ 2=-", or
    "1=1 2=2 3=3 4=4"). When the terminals are numeric they ARE the card's node
    positions and the mapping is authoritative -- a symbol drawn with its pins
    numbered the other way round is legal and common. When they are names (+/-,
    1+/1-) the declaration order is the terminal order, which is the convention
    the stock Simulation_SPICE symbols follow.

    With no Sim.Pins at all, fall back to pin number, sorted numerically so pin
    10 does not land between 1 and 2.
    """
    spec = properties.get("Sim.Pins", "").strip()
    if spec:
        pairs = [p.split("=", 1) for p in spec.split() if "=" in p]
        pairs = [(sym, term) for sym, term in pairs if sym in placed]
        if pairs:
            if all(term.isdigit() for _, term in pairs):
                return [sym for sym, _ in sorted(pairs, key=lambda p: int(p[1]))]
            return [sym for sym, _ in pairs]
    return sorted(placed, key=lambda n: (len(n), n))


def _value_from_properties(properties: Dict[str, str], lib_id: str) -> str:
    """Rebuild a card's value from the Sim.* properties KiCad stores."""
    device = properties.get("Sim.Device", "").upper()
    params = properties.get("Sim.Params", "").strip()
    sim_type = properties.get("Sim.Type", "").upper()
    value = properties.get("Value", "").strip()

    if device == "SPICE":
        return params or value
    if device in ("V", "I"):
        if sim_type == "DC" or not params:
            return f"DC {value}"
        fields = dict(re.findall(r"(\w+)\s*=\s*([^\s]+)", params))
        if sim_type == "SIN":
            ordered = [fields.get(k) for k in ("dc", "ampl", "f", "td", "theta")]
            return "SINE(" + " ".join(v for v in ordered if v) + ")"
        if sim_type == "PULSE":
            ordered = [fields.get(k) for k in ("y1", "y2", "td", "tr", "tf", "pw", "per")]
            return "PULSE(" + " ".join(v for v in ordered if v) + ")"
        if sim_type == "PWL":
            return "PWL(" + fields.get("pwl", "").strip('"') + ")"
        return params
    if device in ("Q", "M", "J"):
        # A transistor card's whole value is the model it names. KiCad stores
        # that in Sim.Model; Value carries the same string because it is what
        # the symbol shows, and either will do. Reading Sim.Model first matters
        # for a schematic edited in KiCad, where the model can be reassigned in
        # the simulation dialog without the Value field being touched.
        return (properties.get("Sim.Model", "").strip() or value)
    if lib_id.startswith("Device:"):
        return value
    return params or value


def read_kicad_sch(path: str, **kwargs) -> Deck:
    """Convenience: the Deck only, warnings discarded. Use kicad_sch_to_deck to see them."""
    return kicad_sch_to_deck(path, **kwargs).deck
