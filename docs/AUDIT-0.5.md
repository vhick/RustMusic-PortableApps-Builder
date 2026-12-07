# RustMusic 0.5.x architecture audit — 2026-12-07

Evidence labels: SOURCE-INSPECTED unless stated otherwise; no Windows runtime tests have been run here.

## Version/source
- GitHub release **v0.5.2**, released **2026-12-06**, short source commit `018fcf5` displayed on its GitHub release. Actual *full* commit SHA will be checked at build time by git and recorded in `BUILD-IDENTITY.json`.
- Official release announcement: https://github.com/larevuegeek/rustmusic-desktop/releases/tag/v0.5.2
- `v0.5.0` replaces the entire Tauri/Svelte UI with Rust + **karbon-ui**. Root `Cargo.toml` is the source manifest; root `Cargo.lock` holds Rust deps. The 0.4.x `package.json`, `src-tauri`, and npm build script are no longer present in this release.
- Official build procedure: https://raw.githubusercontent.com/larevuegeek/rustmusic-desktop/v0.5.2/.github/workflows/release.yml uses `cargo build --release --target x86_64-pc-windows-msvc`. It explicitly does **not** use `--locked`; the effective lockfile hash is recorded after building.
- Icons specified in Cargo.toml: `icons/icon.ico`, `icons/32x32.png`, `icons/128x128.png`, `icons/128x128@2x.png`; GPL-3.0-only license. Native Windows executable is `rustmusic.exe` under `target/x86_64-pc-windows-msvc/release/`.

## Actual storage and host-interaction evidence

| Finding / component | Source file | Path / behavior | b1r2 treatment | Verification |
|---|---|---|---|---|
| Native app-data root | `src/app/platform/paths.rs` | `RUSTMUSIC_DATA_DIR` if present; otherwise `dirs::data_dir()`, normal Windows AppData | Launcher sets child-specific absolute `Data/Store` env var before start | SOURCE-INSPECTED, runtime NOT YET VERIFIED |
| App configuration and cover cache | `src/app/platform/paths.rs` | `app_config_dir`, `app_data_dir`, `covers_dir` all honor the override | Same env, no host directory harvesting | SOURCE-INSPECTED |
| SQLite database | `src/helper/database/sqlite.rs` | Uses `paths::data_root()`, writes `com.larevuegeek.rustmusic/rustmusic.db` | `Data/Store/com.larevuegeek.rustmusic/...`; existing 0.4.x Data/Store reused | SOURCE-INSPECTED |
| Logs / panic reports | `src/lib.rs`, `init_logger()` | Uses app-specific data root + `logs` | `Data/Store/com.larevuegeek.rustmusic/logs` | SOURCE-INSPECTED |
| Karbon UI local state | `src/app/launch/window.rs` | `karbon_ui::storage::open_local(app_data_dir()/ui-local.json)` | Child-specific root override | SOURCE-INSPECTED |
| Legacy audio preference JSON | `src/core/settings_manager/settings_manager.rs` | Default HOME/USERPROFILE `~/.rust-music/config.json` | Source patch adds `RUSTMUSIC_DATA_DIR` preference to `Data/Store/.rust-music/config.json` | STATIC-VALIDATED on fixtures; runtime NOT YET VERIFIED |
| Login autostart | `src/core/system/autostart.rs` | On Windows uses installed-app shared `HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run` value `RustMusic` | Source guard refuses setting/removing when portable mode env is present | STATIC-VALIDATED on fixture, runtime NOT YET VERIFIED |
| Automatic autostart refresh | `src/app/launch/window.rs` | When database setting `auto_start=true`, calls above `autostart::set(true)` | Guard prevents overwriting existing installed copy startup entry | SOURCE-INSPECTED, runtime NOT YET VERIFIED |
| Native updater | Cargo `karbon-updater` dependency | Can apply conventional installed-app updates | NOT YET VERIFIED/NOT DISABLED. User must NOT invoke in-app install; update through builder ZIP/PAF only | UNRESOLVED functionality/safety limitation |
| Tray, native notifications, SMTC | New native karbon-ui/Windows application | Host-owned OS caches/registrations possible | No unverified cleanup or TraceGuard. Manual acceptance inspection required | NOT YET VERIFIED |

## Important distinctions
- Existing music files, playlists exported to user-selected folders, and media tag edits are **user content**, not traces to harvest.
- `RUSTMUSIC_DATA_DIR` is an official upstream-supported path override; b1r2 does not globally change APPDATA, HOME, or Windows TEMP.
- The native v0.5+ application source still must be compiled from the verified upstream release tag and its source changes must be archived in the modified source ZIP.
- The v0.4.x Tauri version still has its own b1r1 adapter; do not apply Tauri patches to the native v0.5.x source.
- Runtime compiler success, interactive playback and installer upgrade are separate acceptance gates. Do not equate them.
