"""Synthetic, static contract tests. DO NOT mistake these for a Windows runtime test."""
import importlib.util,json,re,sys,tempfile,unittest,zipfile
from pathlib import Path
KIT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(KIT/'scripts'))
from portable_adapter import adapt
from package_portable import check_pe
from validate_portable import validate_zip

class BuilderTests(unittest.TestCase):
    def test_adapter_with_real_source_anchors_in_synthetic_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); rust=root/'src-tauri'/'src'
            paths={
                'helper/mod.rs':'pub mod database;\n',
                'helper/database/sqlite.rs':'let d = dirs::data_dir();\n',
                'lib.rs':'let d = dirs::data_dir();\n.plugin(tauri_plugin_updater::Builder::new().build())\n',
                'core/settings_manager/settings_manager.rs':'let home_dir = std::env::var_os("USERPROFILE");\nlet mut config_path = home_dir;\n// .rust-music\n',
            }
            for name,content in paths.items():
                f=rust/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(content,encoding='utf-8')
            tauri={'identifier':'com.larevuegeek.rustmusic','mainBinaryName':'RustMusic','version':'0.4.4',
                   'app':{'windows':[{}]}}
            (root/'src-tauri'/'tauri.conf.json').write_text(json.dumps(tauri))
            (root/'package.json').write_text(json.dumps({'version':'0.4.4'}))
            upd=root/'src/lib/services/updater/updater.service.ts'; upd.parent.mkdir(parents=True)
            upd.write_text('pendingUpdate.downloadAndInstall(\nexport function initUpdaterAutoCheck(\n')
            adapt(root,root/'evidence.json')
            conf=json.loads((root/'src-tauri'/'tauri.conf.json').read_text())
            self.assertEqual(conf['app']['appDirectoriesOverride'],'../../Data/Tauri')
            self.assertEqual(conf['identifier'],'com.larevuegeek.rustmusic.portable.vhick')
            self.assertIn('portable_paths::data_dir()', (rust/'lib.rs').read_text())
            self.assertIn('store_dir()', (rust/'core/settings_manager/settings_manager.rs').read_text())
            self.assertIn('pub mod portable_paths;', (rust/'helper/mod.rs').read_text())
            self.assertIn('PortableApps edition',upd.read_text())

    def test_adapter_rejects_changed_upstream_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); (root/'src-tauri/src/helper').mkdir(parents=True)
            (root/'src-tauri/src/helper/mod.rs').write_text('')
            (root/'src-tauri/tauri.conf.json').write_text(json.dumps({'identifier':'unknown','mainBinaryName':'RustMusic','version':'0.4.4','app':{'windows':[{}]}}))
            (root/'package.json').write_text('{"version":"0.4.4"}')
            with self.assertRaises(AssertionError):adapt(root,root/'evidence.json')

    def test_validates_no_symlink_and_no_parent_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            z=Path(d)/'bad.zip'
            with zipfile.ZipFile(z,'w') as f:
                f.writestr('RustMusicPortable/../evil.txt','bad')
            with self.assertRaises(AssertionError):validate_zip(z)

    def test_pe_validation_rejects_text_and_wrong_arch(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'fake.exe';f.write_text('this is not a Windows executable')
            with self.assertRaises(AssertionError):check_pe(f)

    def test_pinned_actions_only(self):
        workflow=(KIT/'.github/workflows/build-rustmusic-portable.yml').read_text()
        self.assertIn('vhick/Portable-Package-Builder@v1.1.1',workflow)
        self.assertIn('vhick/portable-release-publisher@v1.1.1',workflow)
        self.assertIn('dry-run: \'true\'',workflow)
        self.assertIn('dry-run: \'false\'',workflow)
        self.assertIn('windows-2022',workflow)
        self.assertNotIn('official-tool-url:',workflow)

if __name__=='__main__':unittest.main()

class NativeRust052Tests(unittest.TestCase):
    """Fixtures copied from source-inspected v0.5.2 anchor shapes, not GUI tests."""
    def test_native_cargo_root_detection_and_storage_patch(self):
        from resolve_upstream import detect_source
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            samples={
                'Cargo.toml': '[package]\nname = "rustmusic"\nversion = "0.5.2"\nkarbon-ui = "0.3.38"\nkarbon-updater = "0.3.38"\n',
                'Cargo.lock': '# lockfile fixture\n',
                'src/main.rs':'fn main() {}\n',
                'src/app/platform/paths.rs': '''pub fn data_root() -> Option<PathBuf> {
 match std::env::var_os("RUSTMUSIC_DATA_DIR") {
 Some(dir) if !dir.is_empty() => Some(PathBuf::from(dir)),
 _ => dirs::data_dir(),
 }
}
pub fn app_data_dir() -> PathBuf { data_root().unwrap().join("com.larevuegeek.rustmusic") }
pub fn app_config_dir() -> PathBuf { std::env::var_os("RUSTMUSIC_DATA_DIR").map(PathBuf::from).or_else(dirs::config_dir).unwrap() }
''',
                'src/core/settings_manager/settings_manager.rs':'''use std::{env, fs};
use std::path::PathBuf;
let home_dir = match env::var_os("HOME") {
 Some(path) => PathBuf::from(path),
 None => match env::var_os("USERPROFILE") {
   Some(path) => PathBuf::from(path),
   None => PathBuf::new(),
 },
};
let mut config_path = home_dir;
config_path.push(".rust-music");
''',
                'src/core/system/autostart.rs':r'''// Software\Microsoft\Windows\CurrentVersion\Run
pub fn set(enabled: bool) -> Result<(), String> {
    platform::set(enabled, &program()?)
}
''',
            }
            for name,content in samples.items():
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf-8')
            layout,locks=detect_source(root,'0.5.2')
            self.assertEqual(layout,'native-rust-karbon')
            self.assertIn('Cargo.lock',locks)
            adapt(root,root/'evidence.json')
            self.assertIn('RUSTMUSIC_DATA_DIR', (root/'src/core/settings_manager/settings_manager.rs').read_text())
            self.assertIn('RUSTMUSIC_PORTABLE_MODE', (root/'src/core/system/autostart.rs').read_text())
            self.assertEqual(json.loads((root/'evidence.json').read_text())['source_layout'],'native-rust-karbon')

    def test_no_tauri_build_steps_on_native_branch(self):
        w=(KIT/'.github/workflows/build-rustmusic-portable.yml').read_text()
        self.assertIn("steps.upstream.outputs.layout == 'tauri-svelte'",w)
        self.assertIn("steps.upstream.outputs.layout == 'native-rust-karbon'",w)
        self.assertIn('cargo build --release --target x86_64-pc-windows-msvc',w)
        self.assertIn('BUILDER_REVISION: \'b1r3\'',w)
        launcher=(KIT/'launcher/RustMusicPortable.cpp').read_text()
        self.assertIn('SetEnvironmentVariableW(L"RUSTMUSIC_DATA_DIR"',launcher)
        self.assertIn('SetEnvironmentVariableW(L"RUSTMUSIC_PORTABLE_MODE"',launcher)

class InstallerEngineTests(unittest.TestCase):
    def test_legacy_stage_help_and_display_version(self):
        from prepare_official import prepare
        with tempfile.TemporaryDirectory() as d:
            r=Path(d)/'RustMusicPortable'; (r/'App/AppInfo').mkdir(parents=True); (r/'Other/Source').mkdir(parents=True)
            # No executable execution: prepare only checks path existence.
            (r/'RustMusicPortable.exe').touch()
            p=r/'App/AppInfo/appinfo.ini'
            p.write_text('[Details]\nAppID=RustMusicPortable\n[Version]\nDisplayVersion=0.4.4 (b1r1)\n',encoding='utf-8')
            (r/'Data').mkdir(); (r/'Data/settings.txt').write_text('keep')
            prepare(r)
            self.assertIn('DisplayVersion=0.4.4 b1r1',p.read_text())
            self.assertIn('<body>',(r/'help.html').read_text())
            self.assertIn('CloseEXE=RustMusicPortable.exe',(r/'Other/Source/installer.ini').read_text())
            self.assertEqual((r/'Data/settings.txt').read_text(),'keep')
            before={x: x.read_bytes() for x in (p,r/'help.html',r/'Other/Source/installer.ini')}
            prepare(r)
            self.assertEqual(before,{x:x.read_bytes() for x in before})
    def test_engine_contract_both_workflows(self):
        for p in (KIT/'.github/workflows').glob('*.yml'):
            s=p.read_text()
            self.assertIn('vhick/Portable-Package-Builder@v1.1.1',s)
            self.assertIn('engine: ${{ inputs.installer_engine }}',s)
            self.assertIn('default: custom-nsis',s)
            self.assertIn('- official\n',s)
            self.assertIn('- both\n',s)
            self.assertIn('steps.installer.outputs.custom-installer-file',s)
            self.assertIn('steps.installer.outputs.official-installer-file',s)
            self.assertIn('validate_selected_installers.ps1',s)
        self.assertIn('{revision}-{args.engine}',(KIT/'scripts/resolve_upstream.py').read_text())
