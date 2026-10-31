# 🔍 Architecture audit — EDITOR.simulator.SPICE (2026-10-30)

Audited against the APK.audio multi-repo architecture standard: coupling, boundaries, duplication, contracts.
← [Audits](INDEX.md) · Improvements: [🛣Roadmap/IMPROVEMENTS.md](../%F0%9F%9B%A3Roadmap/IMPROVEMENTS.md)

## Bounded context
A plain-Python signal-path SPICE toolchain: factors a plant's signal path into an ngspice deck, converts circuits between ngspice / KiCad `.kicad_sch` / DXF through one `Deck`, runs ngspice in batch, grades results against limits. ~10 k lines Python (of which `kicad_symbols.py` is 5.2 k lines of KiCad symbol data). (A 3-line Rust stub was removed in the remediation.) Runs from a checkout; serves no page and publishes nothing. Sampled: `Cargo.toml`, `src/main.rs`, `CONTRACTS.md`, `display.json`, `conftest.py`, imports of every module, the external-binary adapters, test layout.

## Context map
| Talks to | How (topic / endpoint / file / import) | Relationship |
|---|---|---|
| ngspice (external binary) | `subprocess` in `ngspice_run.py` (`NGSPICE = shutil.which("ngspice")`) | Anti-Corruption Layer (local adapter) |
| kicad-cli (external binary) | `subprocess` in `kicad_io.py` (`KICAD_CLI` env), with a pure-Python geometric fallback | Anti-Corruption Layer |
| KiCad symbol libraries | vendored as `kicad_symbols.py` (`SYMBOL_LIB_VERSION = "20241209"`, CC-BY-SA) | Conformist (copied data) |
| APK:OS Launch Pad | `display.json` (name, icon, `requires`, `entry: README.md`) | Conformist |
| EDITORS.CAD.Like.audio | vendors `fixtures/sample_plant.dxf`; its reader is tested on it (deck intact) | Published Language (one fixture) |
| Bus | none — `CONTRACTS.md` says so | none |

**Remediated 2026-10-30:** every improvement delivered — see [🌍Publishing/DELIVERY.md](../%F0%9F%8C%8DPublishing/DELIVERY.md#delivered-from-the-2026-10-30-audit).

## Scorecard
| Category | Score (0–3) | Finding |
|---|---|---|
| Coupling & Cohesion | 3 | Python is self-contained (only `sys.path.insert` of its own folder); test inputs are its own `fixtures/`; no crate, no cross-repo path. |
| Boundary Integrity | 3 | Both external tools sit behind one module each (`ngspice_run.py`, `kicad_io.py`) and everything else speaks `Deck` (`spice_io.py`); kicad-cli has a geometric fallback so the tool is optional. |
| Duplication Control | 3 | KiCad symbol geometry is vendored with version and licence recorded. Its DXF writer sits beside the CAD editor's, but the two are held to one fixture: the CAD reader is tested on what this writes. |
| Testing & Contracts | 3 | Strong tests with a blocking/advisory split by `REQUIRES`, run by `./check.sh` (by hand, per the house rule). |
| Change management | 3 | `CONTRACTS.md` says "no bus surface" and lists the file contracts it keeps; no dead crate. |
Score key: 3 meets the standard · 2 minor gaps · 1 significant gaps · 0 absent / violated.

## Findings
1. **Good — adapters around every external tool.** `ngspice_run.py` and `kicad_io.py` are the only places that know about the tools.
2. **Good — the test split is principled.** `conftest.py` marks tests from each class's `REQUIRES` so the pure-Python two thirds can block while ngspice/kicad tests stay advisory — and the files still run under plain `python3`.
3. **Good — one fixture holds two DXF writers together.** `fixtures/sample_plant.dxf` is pinned here and opened by the CAD editor's reader in its own suite.
