# Operator manual: SPICE Simulator

## Purpose

This tool describes a signal path once. It converts that description between an ngspice deck, a KiCad schematic and a DXF drawing. It runs the deck in ngspice and grades the results against limits. It has no page. You use it from a shell.

![Real output of the converter on the sample plant](../📸Shots/spice-info.png)

Figure 1. Output of `python3 convert.py fixtures/sample_plant.cir --info`.

## Before you start

- You need Python 3.
- To solve a circuit, you need `ngspice` on the path.
- To export a netlist with KiCad, you need `kicad-cli` on the path. The tool works without it.
- To run the tests, you need `pytest`.

## Convert a file

1. Go to the repository folder.
2. To describe a file, run `python3 convert.py <input> --info`.
3. To convert, run `python3 convert.py <input> <output>`.
4. Read the report line by line.

The extension of each file selects the format.

| Format | Extensions | Read | Write |
|---|---|---|---|
| ngspice deck | `.cir`, `.net`, `.sp`, `.spice`, `.ckt` | yes | yes |
| KiCad schematic | `.kicad_sch` | yes | yes |
| DXF | `.dxf` | yes, only from this tool | yes |
| IFC | `.ifc` | no | yes |

5. Add `--no-flatten` to keep subcircuit calls.
6. Add `--no-kicad-cli` to use only the built-in geometric reader.

## Run the worked example

1. Run `python3 examples/av_matrix.py`.
2. Read the grade report. The example ends with `OVERALL: PASS` when every limit is met.
3. Open the files in `out/`.

## Solve a netlist

1. Run `python3 ngspice_run.py <netlist.cir>`.
2. Read the result.

## Test

1. Run `./check.sh`. The pure Python lane must pass.
2. Run `./check.sh --strict` to also block on the KiCad and ngspice lanes.

## Troubleshooting

| Problem | Cause | Action |
|---|---|---|
| The tool raises `UnterminatedPath`. | A destination has no real load. | Give the sink a finite load. |
| A DXF gives `NoManifestError`. | The DXF has no `APK_SPICE` layer. | Convert the circuit with this tool first. |
| The KiCad warning says `not on PATH`. | `kicad-cli` is missing. | Install KiCad, or use the geometric reader. |
| The KiCad export lists skipped cards. | No honest symbol exists for that element. | Draw the element by hand. |
| The solver reports a failure. | ngspice refused the deck. | Read the ngspice message. |

## Limits

- The tool does not read an arbitrary DXF drawing.
- The geometric KiCad reader does not follow hierarchical sheets or buses.
- A foreign deck becomes generic blocks, not named plant parts.
- Nothing runs the tests for you.
