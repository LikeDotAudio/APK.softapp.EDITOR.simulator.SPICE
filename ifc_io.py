#!/usr/bin/env python3
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
"""
🏗️ SPICE -> IFC model (ifc_io.py)
--------------------------------------------------------------------------------------
Author: Anthony P. Kuzub (i @ Like . audio)

Every export that offers .dxf also offers .ifc (ROAD-3598), and every DXF carries
its objects' IFC data on the hidden APK_IFC layer. This is the deck's model:

    IfcProject  the deck (Name = its title), lengths in mm
    IfcSite     contains every card
    a card      IfcElectricAppliance USERDEFINED (ObjectType = its kind word:
                resistor, capacitor, vsource ...; Name = Tag = its refdes),
                placed where deck_to_dxf draws its box (x, y in mm), with
                APK_SpiceCard (Card = the card line, Value, Letter)
    a terminal  IfcDistributionPort SOURCEANDSINK / ELECTRICAL, nested on its card
                (Name <ref>:<n>, n from 1 in card order)
    a net       IfcDistributionCircuit ELECTRICAL (Name = the node), its
                terminals assigned (IfcRelAssignsToGroup)

GlobalIds are the one rule (vendor/apkaudio_contracts/ifc_guid.py, a byte copy of
contracts/python/apkaudio_contracts/ifc_guid.py): uuid5 of spice/<title>/..., so
the same deck writes the same file. Standard library only. The DXF side is
dxf_io.deck_to_dxf(..., with_ifc=True), which puts this model's objects on the
DXF's hidden APK_IFC layer (vendor/apkaudio_contracts/ifc_dxf.py, apk-ifc-dxf/1).
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from spice_io import Deck
from vendor.apkaudio_contracts.ifc_guid import ifc_guid


def _s(text) -> str:
    """A STEP string literal ('' and \\\\ and per-character \\X2\\ / \\X4\\), as contracts encodeString."""
    out = ["'"]
    for ch in str(text):
        cp = ord(ch)
        if ch == "'":
            out.append("''")
        elif ch == "\\":
            out.append("\\\\")
        elif 32 <= cp < 127:
            out.append(ch)
        elif cp <= 0xFFFF:
            out.append("\\X2\\%04X\\X0\\" % cp)
        else:
            out.append("\\X4\\%08X\\X0\\" % cp)
    out.append("'")
    return "".join(out)


def _r(x: float) -> str:
    """A STEP REAL, as contracts formatReal: '3.' for whole numbers, else shortest with '.' and 'E'."""
    x = float(x) + 0.0
    if x.is_integer() and abs(x) < 1e21:
        return "%d." % int(x)
    s = repr(x)
    if "e" in s:
        mant, exp = s.split("e")
        if "." not in mant:
            mant += "."
        return f"{mant}E{int(exp)}"
    return s


def card_positions(deck: Deck) -> Dict[str, Tuple[float, float]]:
    """Where deck_to_dxf draws each card's box (its lower-left corner), by ref."""
    from dxf_io import COL_W, ROW_H, _ranks  # noqa: PLC0415 (dxf_io imports this module lazily too)
    rank = _ranks(deck)
    by_column: Dict[int, List] = {}
    for card in deck.cards:
        by_column.setdefault(rank[card.ref], []).append(card)
    out = {}
    for column in sorted(by_column):
        for row, card in enumerate(by_column[column]):
            out[card.ref] = (column * COL_W, -row * ROW_H)
    return out


def deck_model(deck: Deck, flatten: bool = True, file_name: str = "") -> Tuple[str, List[dict]]:
    """The deck as IFC4X3_ADD2 STEP text (see the module doc), and its objects as apk-ifc-dxf/1
    blobs (project, site, every card and terminal and net: GlobalId, entity, Name, psets, its own
    STEP line, and where deck_to_dxf draws it) for the DXF's hidden APK_IFC layer."""
    if flatten and deck.subckts:
        deck = deck.flatten()
    title = deck.title or "untitled deck"
    gid = lambda *roles: ifc_guid("spice", title, *roles)  # noqa: E731
    lines: List[str] = []
    blobs: List[dict] = []

    def add(text: str) -> str:
        lines.append(f"#{len(lines) + 1}={text};")
        return f"#{len(lines)}"

    def obj(guid: str, entity: str, text: str, name: str, at=(0.0, 0.0), tag=None, psets=None) -> str:
        ref = add(f"{entity}({_s(guid)},{text})")
        blob = {"guid": guid, "ifc": entity, "name": name, "step": lines[-1], "at": {"x": at[0], "y": at[1]}}
        if tag:
            blob["tag"] = tag
        if psets:
            blob["psets"] = psets
        blobs.append(blob)
        return ref

    unit = add("IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)")
    units = add(f"IFCUNITASSIGNMENT(({unit}))")
    project = obj(gid("project"), "IFCPROJECT", f"$,{_s(title)},$,$,$,$,$,{units}", title)
    site = obj(gid("site"), "IFCSITE", "$,'Site',$,$,$,$,$,$,$,$,$,$,$", "Site")
    add(f"IFCRELAGGREGATES({_s(gid('rel', 'aggregates', 'site'))},$,$,$,{project},({site}))")

    at = card_positions(deck)
    elements: List[str] = []
    ports_by_node: Dict[str, List[str]] = {}
    for card in deck.cards:
        x, y = at.get(card.ref, (0.0, 0.0))
        point = add(f"IFCCARTESIANPOINT(({_r(x)},{_r(y)},0.))")
        axis = add(f"IFCAXIS2PLACEMENT3D({point},$,$)")
        placement = add(f"IFCLOCALPLACEMENT($,{axis})")
        ref = card.emit_ref()
        props = {"Card": card.to_spice(), "Letter": card.letter}
        if card.value:
            props["Value"] = card.value[:255]
        el = obj(gid("card", card.ref), "IFCELECTRICAPPLIANCE",
                 f"$,{_s(ref)},$,{_s(card.kind)},{placement},$,{_s(ref)},.USERDEFINED.",
                 ref, (x, y), ref, {"APK_SpiceCard": props})
        elements.append(el)
        ports = []
        for n, node in enumerate(card.nodes, start=1):
            p = obj(gid("card", card.ref, "pin", str(n)), "IFCDISTRIBUTIONPORT",
                    f"$,{_s(f'{ref}:{n}')},$,$,$,$,.SOURCEANDSINK.,.NOTDEFINED.,.ELECTRICAL.", f"{ref}:{n}", (x, y))
            ports.append(p)
            ports_by_node.setdefault(node, []).append(p)
        if ports:
            add(f"IFCRELNESTS({_s(gid('rel', 'nests', card.ref))},$,$,$,{el},({','.join(ports)}))")
        values = [add(f"IFCPROPERTYSINGLEVALUE('Card',$,IFCTEXT({_s(props['Card'])}),$)"),
                  add(f"IFCPROPERTYSINGLEVALUE('Letter',$,IFCIDENTIFIER({_s(props['Letter'])}),$)")]
        if "Value" in props:
            values.append(add(f"IFCPROPERTYSINGLEVALUE('Value',$,IFCLABEL({_s(props['Value'])}),$)"))
        pset = add(f"IFCPROPERTYSET({_s(gid('pset', card.ref, 'APK_SpiceCard'))},$,'APK_SpiceCard',$,({','.join(values)}))")
        add(f"IFCRELDEFINESBYPROPERTIES({_s(gid('rel', 'props', card.ref, 'APK_SpiceCard'))},$,$,$,({el}),{pset})")
    if elements:
        add(f"IFCRELCONTAINEDINSPATIALSTRUCTURE({_s(gid('rel', 'contains', 'site'))},$,$,$,({','.join(elements)}),{site})")
    for node in sorted(ports_by_node):
        net = obj(gid("net", node), "IFCDISTRIBUTIONCIRCUIT", f"$,{_s(node)},$,$,$,.ELECTRICAL.", node)
        add(f"IFCRELASSIGNSTOGROUP({_s(gid('rel', 'net', node))},$,$,$,({','.join(ports_by_node[node])}),$,{net})")

    name = file_name or (title.replace(" ", "_") + ".ifc")
    text = "\n".join([
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
        f"FILE_NAME({_s(name)},'1970-01-01T00:00:00',('APK.audio'),('APK.audio'),'EDITOR.simulator.SPICE','APK.audio','');",
        "FILE_SCHEMA(('IFC4X3_ADD2'));",
        "ENDSEC;",
        "DATA;",
        *lines,
        "ENDSEC;",
        "END-ISO-10303-21;",
        "",
    ])
    return text, blobs


def deck_to_ifc(deck: Deck, flatten: bool = True, file_name: str = "") -> str:
    """The deck as IFC4X3_ADD2 STEP text."""
    return deck_model(deck, flatten, file_name)[0]


def ifc_blobs(deck: Deck, flatten: bool = True) -> List[dict]:
    """The deck's objects as apk-ifc-dxf/1 blobs, each at its box on the drawing."""
    return deck_model(deck, flatten)[1]


def write_ifc(deck: Deck, path: str, flatten: bool = True) -> str:
    import os  # noqa: PLC0415
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write(deck_to_ifc(deck, flatten=flatten, file_name=os.path.basename(path)))
    return path
