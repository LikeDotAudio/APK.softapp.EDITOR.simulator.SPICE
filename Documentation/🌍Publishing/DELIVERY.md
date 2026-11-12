# EDITOR.simulator.SPICE delivery

- **Repository:** https://github.com/LikeDotAudio/APK.softapp.EDITOR.simulator.SPICE (private),
  a submodule of the APK.audio monorepo at `PODS/POD.THIN/Softapps/EDITORS/EDITOR.simulator.SPICE`.
- **Build:** the Python needs no build; it runs from a checkout with Python 3 and the standard
  library. ngspice and kicad-cli are optional, found on PATH. There is no Rust crate (removed
  2026-10-30).
- **Tested:** `./check.sh` — `pytest -m "not needs_kicad and not needs_ngspice"` (blocking), then
  `-m needs_kicad` and `-m needs_ngspice` (advisory; `--strict` makes them blocking). Run by hand
  before pushing; no CI.
- **Images:** `PODS/POD.THIN/WEB.Frontend-Assets/Docker/Dockerfile` copies the whole
  `PODS/POD.THIN/Softapps` tree to `/srv/www/Softapps` (web-static). The root `.dockerignore`
  drops every `PODS/POD.THIN/Softapps/**/*.py` (`.dockerignore:81`), so none of this module's Python
  reaches an image; what lands is `display.json`, `CONTRACTS.md`, `README.md`, `check.sh`, `fixtures/`
  (about 180 kB), the `renames/` records and the wiki. web-static's nginx answers `.py`, `.rs` and `.toml` with 404
  (`PODS/POD.THIN/WEB.Frontend-Assets/Docker/nginx.conf:46`).
  `PODS/POD.THICK/NODE.BareMetal/Docker/Dockerfile` also copies the Softapps tree into its build
  stage, for another crate; it does not build this one.
  Storage-Portal (`DATABASE.server.SQL`, :8080) no longer carries a copy: its nginx proxies
  `/APK:Softapps/` and `/Softapps/` to web-static (PLAN-3421.01,
  `PODS/POD.database/DATABASE.server.SQL/Docker/Dockerfile:35`).
- **Where it lands:** `APK:Softapps/EDITORS/EDITOR.simulator.SPICE/` on web-static, and through
  the :8080 proxy. The simulation code runs only on a developer machine, from a checkout.
- **After an edit:** run `PODS/POD.manager/MANAGER.Docktor/K8/up-stack.sh WEB.Frontend-Assets`.
  A `DATABASE.server.SQL` rebuild is no longer needed for Softapps since PLAN-3421.01. Commit in
  this repository, then bump the submodule pointer in APK.audio.

## Delivered 2026-11-06

From this repository's own commits (the commit message is the record):

- convert.py writes .ifc; the DXF carries the deck's IFC on the hidden APK_IFC layer (ROAD-3598) (`d6e6378`)

## Delivered from the 2026-10-30 audit

- **One command runs the suite** — `./check.sh`: the blocking pure-Python lane, then the kicad and ngspice lanes when their binaries are on PATH (advisory; `--strict` blocks). `conftest.py`'s header now names it. The tests no longer read DATA.KICAD by a four-level path: `fixtures/full_matrix_sim.cir.gz` is a frozen copy of the 30x30 research netlist. Verified: `./check.sh` — 44 blocking, 15 kicad, 20 ngspice, all passed.
- **Rust stub removed** — `Cargo.toml` and `src/main.rs` deleted, and with them the unused path dependency into `POD.THICK/NODE.BareMetal` and the unused serde/tokio. `display.json` now declares `entry: README.md` / `tech: python`, so the Launch Pad tile opens the README instead of `Cargo.toml` (which web-static refuses); the description says it is a toolchain run from a checkout. The OS's walker (`WEB.OsApi` `osapi/apps.py`) picks this up from `display.json` at the next walk.
- **CONTRACTS.md tells the truth** — rewritten as "No bus surface today" plus the file contracts it does keep (the DXF `APK_SPICE` manifest, the `.cir` round trip, the KiCad netlist) and what checks each; the `SIMULATION:engine:SPICE` and `APK:PODS/contracts` names are gone.
- **The CAD editor opens what this writes** — `fixtures/sample_plant.{cir,dxf}` are pinned to the writers by `test_io_roundtrip.py` (`TestDxf`: fixture equals writer output; plain-ASCII code/value pairs, sections closed, EOF). EDITORS.CAD.Like.audio vendors the .dxf and tests that its reader opens it, keeps the deck on `APK_SPICE`, and saves it back out with the deck intact (`src/io/importDxf/spiceDxf.test.ts`, which also byte-compares with this repo's fixture when checked out beside it). Verified: `./check.sh`; CAD `npm test`.
- **DS-01 display.json declares entry and tech** (from the SDK/contracts audit) — delivered with "Rust stub removed" above: `"tech": "python"`, `"entry": "README.md"` (the toolchain has several CLIs — `convert.py`, `examples/`, `check.sh` — and the README is where they are explained; web-static refuses `.py`). `OS/system/project-apps.json` still lists `Cargo.toml` until it is regenerated (handoff filed).

## Delivered 2026-11-12

From this repository's own commits (the commit message is the record):

- ROAD-3770: kicad_symbols.py — the 23 KiCad symbols move to kicad_symbols.kicad_sym (`0c1bd4a`)
- ROAD-3770: kicad_io.py split — export and import in their own modules (`7f7da31`)

## Releases
- **Released `2.0.0`, tag `v2.0.0`** (2026-11-01, ROAD-3452, the owner's V2) — no SDK pin; every manifest says 2.0.0; GitHub release `v2.0.0`.
