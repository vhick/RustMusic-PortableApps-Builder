# RustMusic PortableApps 0.5.x acceptance — NOT YET VERIFIED

## Static tests run for kit b1r2
- `python -m unittest discover -s tests -v` (7 passing local, including Rust 0.5 fixture source-adapter and dual-layout workflow assertions).
- `python -m py_compile scripts/*.py`.
- GitHub workflow YAML parsing and expected pinned action tag checks.
- ZIP creation/integrity and SHA-256 of builder source kit.

## Verify with actual GitHub Actions Windows runner
1. `Resolve stable release`: must report upstream tag, exact 40-char SHA, `source_layout=native-rust-karbon`, original Cargo.lock SHA-256.
2. `Check action contracts`: must verify the pinned `vhick/Portable-Package-Builder@v1.1.1` and `vhick/portable-release-publisher@v1.1.1` action.yml interfaces.
3. `Apply source adapter`: inspect new native settings/autostart changes. A changed anchor must fail instead of applying an unsafe patch.
4. `Compile native-Rust RustMusic`: `cargo build --release --target x86_64-pc-windows-msvc` must produce a real PE with valid architecture.
5. `Compile launcher`: actual VC++ PE `RustMusicPortable.exe` rather than a script or placeholder.
6. Stage validated PortableApps ZIP; validate all embedded binaries, official icons, release ID, empty Data/Store, and SHA-256.
7. Build selected installer(s) through shared builder; validate each actual installer binary and checksum. Publishing runs dry-run first.

## MANUAL WINDOWS TESTS (all NOT YET VERIFIED)
- Back up old `Data` first. Start root `RustMusicPortable.exe`, verify player launches and can play a local sample without errors.
- Change audio output, settings, create a playlist, close fully (not just hide to tray), relaunch; verify settings retained.
- Confirm `Data/Store/com.larevuegeek.rustmusic` receives DB and logs and `Data/Store/.rust-music` receives audio preferences.
- Observe before/after source-specific `%APPDATA%`, `%LOCALAPPDATA%`, `%USERPROFILE%/.rust-music`, HKCU autostart, Start Menu and notification registrations. Preserve installed RustMusic state; do not cleanup unknown paths.
- Set `auto_start` inside portable UI and make sure no shared installed RustMusic `HKCU/.../Run/RustMusic` entry was overwritten, deleted or added. User may see a warning: portable autostart is intentionally blocked.
- Test portable + installed version coexistence; single-instance/tray behavior; media controls, notifications, click-to-open, DLNA and full process exit.
- Move portable folder to another drive and Unicode/spaces path; verify portably stored settings and logs follow it (media library paths might need relinking).
- Verify portable ZIP extraction and installer installation and *upgrade* into an existing folder without deleting Data, including rollback with a matching Data backup.
- IMPORTANT: Do not run the app's native built-in installer updater. It remains an explicit unverified limitation and needs separate source audit/patch before production qualification.
