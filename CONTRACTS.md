# Contracts — EDITOR.simulator.SPICE

**No bus surface today.** This module publishes nothing and subscribes to nothing: no MQTT
topic, no HTTP route, no `config.ini`. It is a Python toolchain used from a checkout
(`convert.py`, `examples/`, the test suite). There is no plugin and no Rust crate (the stub crate
and its unused dependency on NODE.BareMetal's contracts were removed on 2026-10-30).

What it does promise, as files:

| Contract | Where | Checked by |
|---|---|---|
| A DXF it writes carries its deck verbatim as TEXT on the `APK_SPICE` layer, between `APK-SPICE-DECK-BEGIN` / `-END`, lines needing it stored `!B64!`-prefixed | `dxf_io.py` (`manifest_entities`, `extract_netlist`) | `test_io_roundtrip.py` `TestDxf`; EDITORS.CAD.Like.audio opens `fixtures/sample_plant.dxf` with its own reader and keeps the deck (its `spiceDxf.test.ts`) |
| A `.cir` it writes round-trips byte for byte through `parse_netlist` | `spice_io.py` | `test_io_roundtrip.py` |
| A `.kicad_sch` it writes is netlisted by kicad-cli to the same deck | `kicad_io.py` | `test_io_roundtrip.py` (advisory lane, needs kicad-cli) |

If this ever becomes a bus plugin, its topics follow the monorepo's root `contracts/` (topic
builders and the contract version policy) under the current dotted naming — not the old
`SIMULATION:engine:SPICE` / `APK:PODS/contracts` names this file used to carry — and get a
`config.ini` for the contracts validator to lint.

Run the suite: `./check.sh` (see its header for the blocking and advisory lanes).
