# RustMusic PortableApps Builder Kit — b1r3

**Mode:** PORTABLEAPPS ONLY. Source project: https://github.com/larevuegeek/rustmusic-desktop. Windows x64. Community-built, **not** an official PortableApps.com package.

**Why b1r2 was needed (retained in b1r3):** On 2026-12-07, the b1r1 `latest` resolver failed with `work/upstream/package.json` missing. The reason is not a transient GitHub error: RustMusic **v0.5.0 (December 4, 2026) entirely replaced the Tauri/Svelte frontend with native Rust/karbon-ui**. GitHub release **v0.5.2** was published December 6. The v0.4.x package.json, src-tauri and npm build process are no longer applicable to v0.5.x.

**b1r3 source support:** automatic layout detection; retain legacy v0.4.x Tauri/source-build path, add native v0.5.x Cargo/source-build path, fail safely on future unsupported layouts. This source kit is not a precompiled application. Static tests passed locally; the new v0.5.2 Windows compilation, playback, data containment, installer execution and UI/notification behavior have **NOT** been verified here.

**Important updater limitation:** The new Rust 0.5.x `karbon-updater` integration was not independently audited end-to-end. Do not click RustMusic's own "Install update" button. Update through a new GitHub builder ZIP or PortableApps-style installer. This is a remaining acceptance risk, NOT a verified disabled updater. Prior v0.4.x Tauri updater disabling remains unchanged. Windows autostart registration is blocked by the new source patch while the portable launcher runs, avoiding changes to an installed copy's `HKCU\\...\\Run` entry.

## Beginner-friendly upgrade using GitHub Desktop

1. Back up your existing `RustMusicPortable/Data` directory somewhere safe. Do not move music-library folders.
2. Exit RustMusic fully from its tray icon. Do not delete or replace the existing `Data` folder.
3. Download/extract the **b1r3 builder ZIP** into your existing separate GitHub Desktop **builder** repository's working folder (not inside an extra folder). Keep `.github/workflows` files. This changes builder source files only, not your installed application.
4. Open GitHub Desktop, review changed files and commit e.g. `b1r3: support native RustMusic 0.5.x`, then **Push origin**.
5. In the builder repository GitHub webpage: **Actions > RustMusic PortableApps - Source Build > Run workflow**. Choose `version=latest` (currently verified stable v0.5.2) and leave publish enabled if you want published outputs.
6. Check all build stages, especially `Resolve`, `Compile native-Rust RustMusic`, `Compile genuine Windows launcher`, `Validate ZIP`, `Shared installer`, and `Validate installer`. An old b1r1 workflow will still fail looking for `package.json`; ensure the new b1r3 commit is pushed.
7. When GitHub Actions succeeds, open **Releases** in your **builder repository** (not upstream RustMusic). Download `RustMusicPortable_<version>_b1r3_Win64.zip` or the separate `.paf.exe` installer. Check `SHA256SUMS.txt`.
8. Exit the old portable RustMusic entirely. To upgrade manually: keep the existing `RustMusicPortable/Data`, replace `App`, `Other`, and `RustMusicPortable.exe` from the new ZIP. Do not nest two `RustMusicPortable` folders. Alternatively try the installer with a complete Data backup; real installer upgrade/data preservation is still a Windows acceptance test.
9. Open **RustMusicPortable.exe**. Confirm playlists, music folders, playback, settings, tray, and restart. Check `Data/Store` contains the new database/logs/settings and inspect normal Windows AppData/registry before and after as described under `docs/VALIDATION-0.5.md`.
10. If any issue occurs, stop running the new build; back up its Data separately, restore old binaries and matching **pre-upgrade Data backup**. v0.5 migrates the SQLite database, so replacing EXEs alone is not guaranteed to roll back the database.

## Build/source logic

| Upstream generation | Source identity | Build command | Portable data | Result |
|---|---|---|---|---|
| v0.4.x | `package.json`, `src-tauri/tauri.conf.json` | `npm ci`, `npm run tauri build -- --no-bundle --ci` | Tauri `Data/Tauri` and application `Data/Store` | Legacy known working b1r1 implementation preserved |
| v0.5.x | root `Cargo.toml`, `src/main.rs` | `cargo build --release --target x86_64-pc-windows-msvc` | Upstream `RUSTMUSIC_DATA_DIR=Data/Store`, source-patched `.rust-music` settings | b1r3 new implementation, Windows runtime verification pending |

The v0.5.x upstream release workflow deliberately builds without `--locked`; b1r3 records SHA-256 of the tagged Cargo.lock **and** the effective Cargo.lock after compilation. Full modified source is packaged for GPL compliance.

## Result layout

```text
RustMusicPortable/
  RustMusicPortable.exe          real source-built Windows x64 C++ launcher
  App/
    AppInfo/appinfo.ini
    AppInfo/appicon.ico
    AppInfo/appicon_16.png
    AppInfo/appicon_32.png
    RustMusic/RustMusic.exe      genuine RustMusic app, compiled from tagged source
  Data/
    Store/                      RustMusic SQLite/cache/logs/settings
    Tauri/                      only needed for old Tauri 0.4.x; existing data retained
  Other/Source/                 complete build identity, license, audit evidence
```

Launcher forwards arguments, waits for the app to exit, and sets only child-process-scoped variables `RUSTMUSIC_DATA_DIR` and `RUSTMUSIC_PORTABLE_MODE`. It never modifies global APPDATA, TEMP or USERPROFILE. Paths are derived from the PortableApps root, and direct App/Data reparse points are rejected. Upstream audio/media folders and installed RustMusic profiles are not imported or cleared.

## Two workflows

- **RustMusic PortableApps - Source Build**: exact stable tagged-source checkout, separate 0.4/0.5 source builds, compiled launcher, source ZIP, ZIP validation, pinned shared Package Builder v1.1.1 (custom-nsis default; official or both selectable), pinned Release Publisher v1.1.1, dry-run then publish. Uses `contents: write`; source tag and commit are recorded.
- **RustMusic PortableApps - Installer Only**: for an *already published validated* ZIP. Download exact ZIP + checksum from the calling builder repository, validate, repack installer without recompiling, run release publisher dry-run then publish to a distinct tag. Does not alter application Data.

If installer validation fails, the ZIP remains in output and the job still reports installer failure; do not treat it as a pass. No public release is created when `publish=false`. Source compilation alone never proves tray, notifications, audio, migration, or true portability on a user's Windows desktop.

## Safety and limitations

- Replacing binaries may change the database schema. **Always back up Data first**; the upstream 0.5.0 release explicitly mentions a `rustmusic.db.0.4.bak` created during migration, but maintain your own full backup.
- The new native interface does not use WebView2; the `Data/Tauri` directory may simply remain as harmless previous-version data. Do not delete it until fully satisfied with the migration.
- Do not enable application's portable autostart feature: b1r3 prevents installed-style host autostart registration for the portable process. If you already have a Windows autostart entry from an older version, inspect it manually instead of deleting unknown registry values.
- The 0.5.x self-updater's full behavior is unverified; use only builder-generated updates. OS-managed shell/notification history may still exist. The application may open user-selected music folders, modify tags, serve music over the network, and use OS media controls as intended; those are not portable profile data.
- A green CI build is not proof that playback, PortableApps installer upgrades, source-built launcher operation, notifications, and host-data isolation all work correctly on Windows. Use `docs/VALIDATION-0.5.md` and share failed Actions logs for further fixes.

Read `docs/AUDIT-0.5.md`, `docs/VALIDATION-0.5.md`, and `docs/TROUBLESHOOTING.md` for evidence and tests.

## b1r3 — installer engine selection

Both workflow menus offer `custom-nsis` (default), `official` (the vendor template from PortableApps.com Installer 3.9.26), and `both` (two separate installers). Choose `official` explicitly if you want it. The shared Package Builder is pinned to v1.1.1; the shared Release Publisher remains v1.1.1. The source build release tag ends with the selected engine to avoid skipping an alternate engine. Both installers must pass their independent checks when `both` is selected; if either fails, both installer files are excluded from publication and the validated ZIP is retained.

New application staging includes a real `help.html`, official-compatible DisplayVersion, and an installer.ini that checks the portable launcher and includes installer source. For an older verified release ZIP, Installer Only adjusts the extracted disposable stage when official/both is chosen, leaving the original ZIP, original binary and original build identity unchanged; its installer metadata/help may therefore differ from that original ZIP. This does not migrate or modify user Data.

Expected installer suffixes: `_custom-nsis-b1r3.paf.exe` and `_official-b1r3.paf.exe`. Official means compiled from the vendor installer template, not a certified or endorsed application release. The shared source refresh and RustMusic-specific installer behavior still require Windows verification.
