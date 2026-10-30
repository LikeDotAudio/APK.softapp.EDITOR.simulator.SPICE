# EDITOR.simulator.SPICE delivery

- **Repository:** https://github.com/LikeDotAudio/APK.softapp.EDITOR.simulator.SPICE (private),
  a submodule of the APK.audio monorepo at `PODS/POD.THIN/Softapps/EDITORS/EDITOR.simulator.SPICE`.
- **Build:** the Python needs no build; it runs from a checkout with Python 3 and the standard
  library. ngspice and kicad-cli are optional, found on PATH. The Rust crate builds with
  `cargo build` from this folder, inside an APK.audio checkout only, because of the path
  dependency on `PODS/POD.THICK/NODE.BareMetal/SRC/contracts/rust`. No workspace owns it and no
  Dockerfile builds it.
- **Images:** `PODS/POD.THIN/WEB.Frontend-Assets/Docker/Dockerfile` copies the whole
  `PODS/POD.THIN/Softapps` tree to `/srv/www/Softapps` (web-static). The root `.dockerignore`
  drops every `PODS/POD.THIN/Softapps/**/*.py` (`.dockerignore:81`), so none of this module's Python
  reaches an image; what lands is `display.json`, `CONTRACTS.md`, `Cargo.toml`, `src/main.rs`, the
  `renames/` records and the wiki. web-static's nginx answers `.py`, `.rs` and `.toml` with 404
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
