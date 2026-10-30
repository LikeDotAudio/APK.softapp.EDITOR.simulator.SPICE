# EDITOR.simulator.SPICE principles

EDITOR.simulator.SPICE exists so that a signal path in a plant (a source, a cable run, patch
points, matrix crosspoints, a device under test, a terminated destination) can be written once and
then simulated, drawn and graded from that one description. A circuit has three representations
here: an ngspice deck, a KiCad schematic and a DXF drawing. The Python modules convert between them
through one in-memory `Deck`, run the deck through ngspice, and turn the plant into numeric limits
that a bench measurement can later be graded against. The Rust crate beside them is a placeholder
for a bus plugin that does not exist yet.

## The rules it keeps

1. **A destination node is terminated, or the deck is refused.** `Sink` always emits a load
   resistor and capacitor (`signal_path.py:302`). `Plant.assert_terminated` (`signal_path.py:481`)
   raises `UnterminatedPath` (`signal_path.py:506`) for any sink at or above
   `MAX_REAL_TERMINATION_OHMS` (`signal_path.py:298`), and `to_netlist` calls it before any text is
   written (`signal_path.py:526`). An open destination is only allowed when the caller says so.
2. **Results come from `wrdata`, never from paginated `.print`.** The netlist writer appends a
   `.control` block with `wrdata` (`signal_path.py:573`, `signal_path.py:581`). The pagination-aware
   `parse_print_stream` (`ngspice_run.py:188`) exists only as a fallback.
3. **Inline comments use `;`.** ngspice reads a trailing `*` as a parameter, so every inline
   comment is written with `;` (`signal_path.py:74`, `signal_path.py:555`).
4. **A drawing carries its circuit explicitly; geometry is never guessed at.** Every DXF this code
   writes holds the deck as text on the `APK_SPICE` layer (`dxf_io.py:50`). A DXF without that
   layer raises `NoManifestError` (`dxf_io.py:308`) instead of being reconstructed from lines.
5. **KiCad's own netlister defines a schematic.** `kicad_sch_to_deck` uses `kicad-cli` when it is
   on PATH (`kicad_io.py:653`) and falls back to the geometric reader with a warning that says so
   (`kicad_io.py:655`, `kicad_io.py:658`). An element letter with no honest two-terminal symbol is
   reported as skipped (`_why_skipped`, `kicad_io.py:257`), not drawn as something else.
6. **A recovered plant says how it was recovered.** `PlantImport.exact` (`spice_io.py:552`) is
   true only when the deck carried this code's own structure comments; a traced foreign deck comes
   back as `generic` blocks and is reported as such.
7. **A schematic opens on a machine without KiCad.** The stock symbols are bundled in
   `kicad_symbols.py` (`LIB_SYMBOLS`, `kicad_symbols.py:76`) rather than read from a KiCad install.
8. **Standard library only.** No module imports anything outside the Python standard library and
   its siblings (for example `signal_path.py:45`-`signal_path.py:49`, `kicad_io.py:51`-`kicad_io.py:64`).
   ngspice and kicad-cli are external binaries found on PATH (`ngspice_run.py:38`,
   `kicad_io.py:66`).
9. **A test that needs an external binary says so.** `conftest.py:36` maps `ngspice` and
   `kicad-cli` to pytest marks, so the pure-Python two thirds of the suite can run anywhere and the
   rest is skipped, not failed, where the binaries are missing.
10. **A simulation is graded, not looked at.** `test_the_test.py` turns a plant into `Limit`
    objects (`test_the_test.py:48`) and a `Report` (`test_the_test.py:132`), so the rig is proven
    able to tell a pass from a fail before it grades hardware.

## Where it breaks them

- `display.json` names `"app": "index.html"`, and there is no `index.html`. Under Softapps the
  launcher ignores `app` and opens the first entry marker it finds, which here is `Cargo.toml`; the
  web server answers `.toml` with 404. The softapp has no page a browser can open.
- `src/main.rs` only prints a line. `CONTRACTS.md` describes a bus mailbox under
  `APK.audio/System/Protocols/SIMULATION:engine:SPICE/` (`state`, `telemetry`, `command`, …), but
  nothing in this repository publishes or subscribes to any topic. The `apkaudio-contracts`,
  `tokio` and `serde` dependencies in `Cargo.toml` are unused.
- `Cargo.toml:7` reaches `../../../../POD.THICK/NODE.BareMetal/SRC/contracts/rust`, so the crate
  builds only inside an APK.audio checkout, not from this repository alone.
- `CONTRACTS.md` points at `APK:PODS/contracts` and `./.apk.scripts/check.sh comprotocols`;
  neither exists. The contracts live at the monorepo root `contracts/` and in
  `PODS/POD.THICK/NODE.BareMetal/SRC/contracts/`, and there is no `check.sh`.
- `conftest.py` says the tests are registered in `.apk.scripts/check.sh` as `spice-io`,
  `spice-kicad` and `spice-ngspice`. That script is gone, and `.apk.scripts/smoke.ini` does not
  list this module, so nothing runs the suite automatically.
- The research prototypes are referenced as `../Node rendering - ki cad/`
  (`netlist_to_dxf.py:12`, `signal_path.py:28`, `test_spice_engine.py:15`) and
  `../../Node rendering - ki cad/` (`examples/av_matrix.py:10`). That folder is now
  `PODS/POD.THICK/DATA/DATA.KICAD/SRC/Research/Node rendering - ki cad`.
- `test_io_roundtrip.py:39` builds the same stale path, so the research-netlist test
  (`test_io_roundtrip.py:222`) is always skipped and never fails.
- `CapturePoint.cp_id` (`signal_path.py:386`) is a free string that does not resolve to the live
  capture-point ids; its own docstring says the two id spaces have not been joined.
- `examples/av_matrix.py:39` writes into `out/` beside the module, and the repository has no
  `.gitignore` for it.
