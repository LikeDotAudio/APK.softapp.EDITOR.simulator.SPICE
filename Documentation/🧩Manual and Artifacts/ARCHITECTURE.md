# EDITOR.simulator.SPICE architecture

## Using it

The OS lists Softapps from `PODS/POD.THIN/OS/system/project-apps.json`, which `walk_project()`
(`PODS/POD.THIN/WEB.OsApi/SRC/osapi/apps.py`) builds from the checkout. Under Softapps that walker
reads `name`, `icon`, `description` and `requires` from `display.json` and opens `entry` if it is
declared, otherwise the first file in `APP_ENTRY_MARKERS`. This module has no page, so it declares
`entry: README.md` and `tech: python`: the tile opens the README. In practice it is used from a shell.

From this folder, with Python 3 and optionally `ngspice` and `kicad-cli` on PATH:

```sh
python3 convert.py matrix.kicad_sch matrix.cir    # KiCad -> ngspice deck
python3 convert.py matrix.cir matrix.kicad_sch    # deck -> KiCad
python3 convert.py matrix.cir matrix.dxf          # deck -> DXF (deck embedded on APK_SPICE)
python3 convert.py matrix.dxf matrix.cir          # DXF written here -> deck
python3 convert.py matrix.cir --info              # describe, convert nothing
python3 examples/av_matrix.py                     # the A/V matrix worked example, writes out/
./check.sh                                        # the suite: blocking lane + advisory kicad/ngspice lanes
```

`convert.py` takes `--no-flatten` (keep `.subckt` calls) and `--no-kicad-cli` (geometric reader
only). `KICAD_CLI` names a non-default `kicad-cli`.


## Parts

| Part | File | What it holds |
| :-- | :-- | :-- |
| Signal-path model | `signal_path.py` | `Element`, `Block` factories (`cable`, `coax`, `patch_point`, `pad`, `rc_lowpass`, `crosspoint`), `Source`, `Sink`, `Path`, `Meta`, `CapturePoint`, `Plant`; emits a netlist with a `wrdata` control block. |
| Deck reader/writer | `spice_io.py` | `Card`, `Subckt`, `Deck`; `parse_netlist`, `read_netlist`, `write_netlist`; `plant_to_deck`, `deck_to_plant` with `PlantImport.exact`. |
| KiCad bridge | `kicad_io.py` (the door), `kicad_export.py`, `kicad_import.py`, `kicad_sexp.py` | `deck_to_kicad_sch` / `write_kicad_sch`; `kicad_sch_to_deck` / `read_kicad_sch` via kicad-cli or the geometric S-expression reader. |
| KiCad symbols | `kicad_symbols.py`, `kicad_symbols.kicad_sym` | Bundled `lib_symbols` text and pin positions for 23 stock symbols (R, C, L, D, sources, switch, transmission line, ten transistors). |
| DXF bridge | `dxf_io.py` | `deck_to_dxf` / `write_dxf` with the `APK_SPICE` manifest layer; `dxf_to_deck` / `read_dxf`. |
| IFC bridge | `ifc_io.py`, `vendor/apkaudio_contracts/` | `deck_model`: the deck as IFC objects, for `.ifc` output and the DXF `APK_IFC` layer. |
| Plant drawing | `netlist_to_dxf.py` | `plant_to_dxf`: a layered DXF of a `Plant`, one path per row, coloured by signal state. |
| Converter CLI | `convert.py` | `load`, `save`, `describe`, `main`: any of the three formats to any other. |
| Solver runner | `ngspice_run.py` | `run_netlist` (batch ngspice), `parse_wrdata`, `parse_print_stream` fallback, `Result`. |
| Limits | `test_the_test.py` | `Limit`, `Verdict`, `Case`, `Report`, `run_cases`: grade simulated results against numeric limits. |
| Worked example | `examples/av_matrix.py` | A two-stage video matrix with a patch bay, run in four routing states. |
| Tests | `test_convert.py`, `test_io_roundtrip.py`, `test_spice_engine.py`, `conftest.py`, `check.sh` | Round trips, parser, KiCad, DXF and solver-agreement tests; `conftest.py` marks the ones needing binaries; `check.sh` runs the three lanes. |
| Fixtures | `fixtures/` | `full_matrix_sim.cir.gz` (30x30 research netlist, frozen copy), `sample_plant.{cir,dxf}` (what the writers produce; the CAD editor's reader is tested on the .dxf). |
| Rename records | `renames/*.tsv` | PLAN-44.03 naming passes; historical paths, not locators. |
| Contracts | `CONTRACTS.md` | No bus surface; the file contracts (DXF manifest, `.cir` round trip) and what checks them. |
| Launcher manifest | `display.json` | Name, icon, description, `entry: README.md`, empty `requires`. |

## Data flow

1. **Describe.** A caller builds a `Plant` of `Path`s in Python, or brings a file: an ngspice deck
   (`.cir .net .sp .spice .ckt`), a `.kicad_sch`, or a DXF this toolchain wrote.
2. **Load.** `convert.load` picks the reader by extension: `parse_netlist`, `kicad_sch_to_deck`
   (kicad-cli first, geometric reader second), or `dxf_to_deck` (reads the `APK_SPICE` layer,
   refuses a DXF without it). Every route ends in one `Deck`.
3. **Emit.** `Plant.to_netlist` checks termination and writes the deck with a `.control` block
   that `wrdata`s the probed nodes to a CSV. `Deck.to_spice`, `deck_to_kicad_sch` and
   `deck_to_dxf` write the other two formats from the same `Deck`.
4. **Solve.** `ngspice_run.run_netlist` runs `ngspice -b` in a temporary or given working directory
   and returns a `Result` of time and per-node columns parsed from the `wrdata` file.
5. **Grade.** `test_the_test.run_cases` re-runs a plant in each `Case` (routing state) and checks
   its `Limit`s, producing a `Report` of `Verdict`s.
6. **Draw.** `netlist_to_dxf.plant_to_dxf` writes a layered DXF (`SIG_ACTIVE`, `SIG_OPEN`,
   `NODES`, `LABELS`, `CAPTURE`) of the plant in a given state.

Nothing here reads or writes the MQTT bus, calls an HTTP endpoint, or touches files other than
the ones named on the command line, the solver's working directory and `out/` for the example.
