# EDITOR.simulator.SPICE

A signal-path SPICE toolchain in plain Python: it factors a plant's signal path (cables, patch
points, crosspoints, terminated destinations) into an ngspice deck, converts any circuit between
ngspice, KiCad `.kicad_sch` and DXF through one `Deck`, runs ngspice in batch mode, and grades the
result against numeric limits. It has no bus surface ([CONTRACTS.md](CONTRACTS.md)). It runs from a
checkout; no page is served. Run the suite with `./check.sh`.

- [Principles](Documentation/🏛Philosophy/PRINCIPLES.md) — the rules it keeps, and where it breaks them.
- [Architecture](Documentation/🧩Manual and Artifacts/ARCHITECTURE.md) — how to run it, its parts, and how a circuit flows through them.
- [Delivery](Documentation/🌍Publishing/DELIVERY.md) — the repository, what the images carry, and where it lands.

Remote: https://github.com/LikeDotAudio/APK.softapp.EDITOR.simulator.SPICE

## Manual, contracts and character

- [Operator manual](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/MANUAL.md)
- [Contracts](Documentation/%F0%9F%A4%9DStandards%20and%20Protocols/CONTRACTS.md)
- [Character](Documentation/%F0%9F%8F%9BPhilosophy/CHARACTER.md)
- [Development ideas](Documentation/%F0%9F%92%A1Notes%20and%20Ideas/DEVELOPMENT-IDEAS.md)

<!-- wiki:smoke -->
**Smoke test** — ✅ PASS 1/1 since 2026-11-12 00:40 EST — [results](Documentation/%F0%9F%A7%A9Manual%20and%20Artifacts/SMOKE.md)
<!-- /wiki:smoke -->
