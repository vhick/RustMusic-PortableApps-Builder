# b1r1 -> b1r2 update failure (December 7, 2026)

**Actual b1r1 log:** `RESOLUTION FAILED: [Errno 2] .../work/upstream/package.json` from `scripts/resolve_upstream.py`.

**Cause confirmed from upstream:** RustMusic 0.5.0 rewrote the GUI from Tauri/Svelte to native Rust/karbon-ui; the source root uses `Cargo.toml`, not `package.json`, and the production executable is compiled via Cargo. The old packaging icons/build path also changed.

**Fix in b1r2:** stable GitHub tag resolver detects layout and checks correct manifest; different source adapters and builds for old Tauri/new native. Launcher passes `RUSTMUSIC_DATA_DIR` and safely refuses portable autostart changes. Both use the same prior `Data/Store` path for settings and DB (additional native manual check required).

**If new build fails:** download complete Actions logs ZIP and share it. Do not try random npm install or copy the upstream Windows EXE into an old Tauri package; both bypass source-portability validation. Pay attention to native Cargo compiler errors, updater UI issues, full process shutdown, and installer Data preservation separately.

**Safe fallback:** Until a newer build passes, keep using your last working RustMusic v0.4.4 PortableApps folder and its Data. Do not force a database migration without a backup.
