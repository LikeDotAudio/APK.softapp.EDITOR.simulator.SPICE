# Contracts: EDITOR.simulator.SPICE

The repository also holds a short root page, [CONTRACTS.md](../../CONTRACTS.md). This page is the full list. There is no bus surface, no HTTP route and no `config.ini`.

## Command line

| Command | Arguments | Kept by |
|---|---|---|
| `convert.py` | `input [output] --info --no-flatten --no-kicad-cli` | `convert.py:139` |
| `ngspice_run.py` | `<netlist.cir>` | `ngspice_run.py:266` |
| `check.sh` | `[--strict]` | `check.sh:19` |

## File formats

| File | Promise | Kept by |
|---|---|---|
| ngspice deck | a written `.cir` reads back byte for byte | `spice_io.py:426` |
| DXF | the deck is stored as text on layer `APK_SPICE` between begin and end markers | `dxf_io.py:50` |
| DXF without manifest | refused with `NoManifestError` | `dxf_io.py:308` |
| KiCad schematic | `kicad-cli` netlist first, geometric reader second | `kicad_import.py:45` |
| IFC | each card an `IfcElectricAppliance` with `APK_SpiceCard`; also on the DXF hidden layer `APK_IFC` | `ifc_io.py:85` |
| `wrdata` CSV | the preferred result source; without a `wrdata` file the runner parses the paginated `.print` output | `ngspice_run.py:130`, `ngspice_run.py:77` |

## Exported types and functions

| Item | Kept by |
|---|---|
| `Plant`, `Path`, `Source`, `Sink`, `CapturePoint` | `signal_path.py:412` |
| `cable`, `coax`, `patch_point`, `pad`, `rc_lowpass`, `crosspoint` | `signal_path.py:140` |
| `UnterminatedPath` | `signal_path.py:56` |
| `Deck`, `Card`, `Subckt`, `PlantImport.exact` | `spice_io.py:196` |
| `run_netlist`, `Result`, `NgspiceError` | `ngspice_run.py:77` |
| `Limit`, `Verdict`, `Case`, `Report`, `run_cases` | `test_the_test.py:48` |

## Environment and tools

| Item | Meaning | Kept by |
|---|---|---|
| `KICAD_CLI` | a different `kicad-cli` | `kicad_import.py:32` |
| `ngspice` on PATH | the solver | `ngspice_run.py:38` |
| pytest marks `needs_kicad`, `needs_ngspice` | skip when the binary is missing | `conftest.py:46` |

## Outside standards

SPICE netlist syntax as ngspice reads it. KiCad schematic files. AutoCAD DXF. IFC4X3 through `vendor/apkaudio_contracts` (`apk-ifc-dxf/1`). Stock KiCad symbols are CC-BY-SA, stored in `kicad_symbols.kicad_sym`.

## More contracts

| Item | Contract | Kept by |
|---|---|---|
| DXF manifest text | layer `APK_SPICE` (colour 8), markers `APK-SPICE-DECK-BEGIN` / `-END`; an empty line is stored `!EMPTY!`; a non-ASCII line or one with `%%` is stored `!B64!` + base64 | `dxf_io.py:50` |
| DXF drawing layers | switch cards on `SIG_OPEN` when the control is at most 2.5 V, else `SIG_ACTIVE`; net names on `NODES`, refdes and values on `LABELS` | `dxf_io.py` (`deck_to_dxf`) |
| `.print` / `wrdata` input | `wrdata` with `wr_vecnames` and `wr_singlescale` gives one header row; bare `wrdata` columns are named `col1`, `col2` | `ngspice_run.py:130` |
| `run_netlist` | writes `<name>.cir` in the work folder, runs `ngspice -b` with a 600 s timeout; raises `NgspiceError` on an error line, a non-zero exit or no data rows | `ngspice_run.py:77` |
| Generated netlist layout | title on line 1; `* === path:` and `* -- kind: name [in -> out]` structure comments; `V_CTRL<n>` rails; `V_OPEN<n>` for undriven controls; `.tran`; `.control` with `wrdata` | `signal_path.py` (`Plant.to_netlist`) |
| Work-order header comments | `WORK ORDER`, `EVENT`, `DUT`, `DUT SERIAL`, `OPERATOR`, `NOTES`; `* CP-<id> v(<node>)` capture points | `signal_path.py:360`, `spice_io.py` (`deck_to_plant`) |
| Default switch model | `.model MatrixSW SW(Ron=0.5 Roff=1G Vt=2.5 Vh=0.5)` | `signal_path.py:412` |
| Limit metrics | `gain_decibels`, `isolation_db`, `peak_v`, `rms_v`, with `lo` and `hi` | `test_the_test.py:48` |
| Report JSON | `{meta, result: PASS/FAIL, cases: [{name, rows, result, verdicts: [{limit, capture_point, metric, signal, reference, value, min, max, result, reason}]}]}` | `test_the_test.py` (`Report`) |
| Example outputs | `examples/av_matrix.py` writes to `out/`: per-case `.cir` and `.csv`, `av_matrix_report.json`, `av_matrix_routed.dxf`, `av_matrix_open.dxf`; exit 1 on a failed limit | `examples/av_matrix.py:139` |
| KiCad netlist export | `kicad-cli sch export netlist --format spice`; the leading `/` of net names is removed; on failure the geometric reader is used with a warning | `kicad_import.py:45` |
| KiCad symbol properties read | `Reference`, `Value`, `Sim.Device`, `Sim.Type`, `Sim.Params`, `Sim.Pins`, `APK.Card`, `APK.Comment`; geometry wins over `APK.Card` | `kicad_import.py` |
| Written `.kicad_sch` | generator `apk_spice_engine`, generator version `9.0`, symbols embedded from `kicad_symbols.kicad_sym` | `kicad_export.py` (`_sheet_header`) |
| Module command lines | `python3 dxf_io.py <file.dxf>...`, `kicad_io.py <file>...` and `spice_io.py <file>...` print a summary | `dxf_io.py`, `kicad_io.py`, `spice_io.py` |
| `display.json` | name `SPICE Simulator`, `entry` `README.md`, `tech` `python`; no plugin or service is required | `display.json` |

## Audit coverage

Audit of 2026-12-24.

Read in full: `convert.py`, `check.sh`, `conftest.py`, `display.json`, `CONTRACTS.md` (root).

Read in part: `spice_io.py` (header, element table, `Card`, `deck_to_plant`, `_rebuild_marked`; not the parser body), `dxf_io.py` (header, manifest, `deck_to_dxf`, import), `ngspice_run.py` (header, runner, `wrdata` parser), `signal_path.py` (header, `Meta`, `Plant.add`, `to_netlist`, names of the others), `kicad_import.py` (entry, `kicad-cli` route, card rebuilding), `kicad_export.py` (header, `Device`, sheet and write functions), `test_the_test.py` (`Limit`, `Report`, `run_cases`), `examples/av_matrix.py` (`main`), headers of `kicad_io.py`, `ifc_io.py`, `netlist_to_dxf.py`, `kicad_symbols.py`.

Not read: `kicad_sexp.py`, the tests (`test_*.py` except `test_the_test.py`), `fixtures/`, `renames/*.tsv` (historical records; only the first lines), `kicad_symbols.kicad_sym` (bulk), `vendor/`, `README.md`.
