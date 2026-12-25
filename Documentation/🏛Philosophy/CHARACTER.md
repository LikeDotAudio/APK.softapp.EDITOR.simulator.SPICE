# Character: EDITOR.simulator.SPICE

This is the most talkative code in the family. Its comments teach. Each warning tells you what it cost to learn.

## It names the trap
"Geometry note that costs an afternoon if you get it wrong" (`kicad_io.py:44`). The symbol Y axis points up and the sheet Y axis points down.

## It distrusts a success that is too quick
The solver reader refuses the obvious method. A parser that stops at the first blank line "keeps ~50 of 100,000 rows and reports success" (`ngspice_run.py:16`).

## It insists on physics
"TERMINATION IS MANDATORY." (`signal_path.py:30`) A switch with an open load passes almost all the signal, so the model adds a load.

## It will not guess a drawing
A DXF without the manifest layer is refused, not reconstructed from lines (`dxf_io.py:308`).

## It grades its own grader
`test_the_test.py` proves that the rig can fail before it grades hardware (`test_the_test.py:48`).
