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
| `wrdata` CSV | the only result source | `ngspice_run.py:130` |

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
| pytest marks `needs_kicad`, `needs_ngspice` | skip when the binary is missing | `conftest.py:22` |

## Outside standards

SPICE netlist syntax as ngspice reads it. KiCad schematic files. AutoCAD DXF. IFC4X3 through `vendor/apkaudio_contracts` (`apk-ifc-dxf/1`). Stock KiCad symbols are CC-BY-SA, stored in `kicad_symbols.kicad_sym`.
