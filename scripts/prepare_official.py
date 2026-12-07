#!/usr/bin/env python3
"""Prepare application-specific help and metadata; only operate on disposable staging."""
import argparse, configparser, html, re
from pathlib import Path

def prepare(root):
    if root.name != 'RustMusicPortable' or not (root/'RustMusicPortable.exe').is_file():
        raise ValueError('Expected disposable RustMusicPortable staging')
    ini=root/'App/AppInfo/appinfo.ini'
    text=ini.read_text(encoding='utf-8-sig')
    cfg=configparser.ConfigParser(interpolation=None); cfg.read_string(text)
    if cfg.get('Details','AppID')!='RustMusicPortable': raise ValueError('Unexpected AppID')
    display=cfg.get('Version','DisplayVersion')
    # Normalize only the legacy builder suffix, not arbitrary metadata.
    display=re.sub(r'^([0-9.]+) \((b[0-9]+r[0-9]+)\)$',r'\1 \2',display)
    if not re.fullmatch(r'[0-9A-Za-z ._+\-]+',display): raise ValueError('Unsupported DisplayVersion')
    text,n=re.subn(r'(?m)^DisplayVersion=.*$',lambda _: 'DisplayVersion='+display,text)
    if n!=1: raise ValueError('Expected one DisplayVersion field')
    ini.write_text(text,encoding='utf-8')
    helpfile=root/'help.html'
    if not helpfile.exists():
        helpfile.write_text('''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>RustMusic Portable Help</title></head><body>
<h1>RustMusic Portable</h1><p>Version: '''+html.escape(display)+'''</p>
<p>Launch RustMusicPortable.exe from this folder. Close the application completely (including tray mode) before moving or updating it.</p>
<h2>Your data</h2><p>Settings and application data are kept in Data/Store and, for legacy Tauri builds, Data/Tauri. Back up Data before upgrades. Music files remain in their original locations.</p>
<h2>Updates</h2><p>Use releases from your portable builder repository; do not use the upstream in-app updater. Keep Data when replacing application files. Database changes can prevent rollback without a matching backup.</p>
<h2>Support and license</h2><p>Independent portable packaging of <a href="https://github.com/larevuegeek/rustmusic-desktop">RustMusic</a>, GPL-3.0-only. See Other/Source for license, build identity and source information. This is not a PortableApps.com certified release.</p></body></html>\n''',encoding='utf-8')
    doc=helpfile.read_text(encoding='utf-8-sig')
    if not re.search(r'<(?:!doctype\s+html\b|html\b)',doc,re.I) or not re.search(r'<body\b',doc,re.I) or len(doc)<32: raise ValueError('Invalid root help.html')
    # Do not overwrite user-provided installer configuration.
    installer=root/'Other/Source/installer.ini'
    if not installer.exists():
        installer.write_text('[CheckRunning]\nCloseEXE=RustMusicPortable.exe\nCloseName=RustMusic Portable\n[Source]\nIncludeInstallerSource=true\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();prepare(a.root)
