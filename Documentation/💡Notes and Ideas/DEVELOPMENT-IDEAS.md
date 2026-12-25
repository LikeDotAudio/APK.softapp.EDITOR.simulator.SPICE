# Development ideas: EDITOR.simulator.SPICE

Planned work lives in the APK.audio roadmap. These are directions that the code shows.

## One description, three views
A plant is written once and then simulated, drawn and graded (`signal_path.py:412`). Every converter goes through one `Deck`, so a new format is one reader and one writer.

## Keep the deck inside the drawing
The DXF carries its netlist as text (`dxf_io.py:50`). A CAD editor can open and save it without losing the circuit. The same idea now carries the IFC on a hidden layer (ROAD-3598, `ifc_io.py:85`).

## Join the capture points
`CapturePoint.cp_id` is a free string today (`signal_path.py:386`). The idea of one identifier space between simulation and bench is visible in that class.

## Sparse by design
Only declared routes are emitted (`signal_path.py:34`). A large matrix therefore costs what its routes cost, not what its size suggests.

## Split by subject
ROAD-3770 split the KiCad module into export, import and symbol files (`kicad_io.py:66`). The old name stays as the door for callers.
