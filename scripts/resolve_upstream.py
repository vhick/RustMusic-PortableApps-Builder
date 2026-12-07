#!/usr/bin/env python3
"""Resolve stable numbered GitHub releases, checkout exact upstream tag, detect source generation.
Do not use main or assume a web (Tauri) package.json exists in v0.5+.
"""
import argparse,hashlib,json,os,re,subprocess,sys,urllib.request,urllib.error
from pathlib import Path
REPO='larevuegeek/rustmusic-desktop'; BASE=f'https://api.github.com/repos/{REPO}'
STABLE=re.compile(r'^v?(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?$')
def api(url, missing_ok=False):
    if not url.startswith('https://'): url=BASE+url
    req=urllib.request.Request(url,headers={
        'Accept':'application/vnd.github+json','User-Agent':'RustMusicPortable-Builder/b1r3',
        'X-GitHub-Api-Version':'2022-11-28',
        **({'Authorization':'Bearer '+os.environ['GITHUB_TOKEN']} if os.getenv('GITHUB_TOKEN') else {})})
    try:
        with urllib.request.urlopen(req,timeout=45) as f:return json.load(f)
    except urllib.error.HTTPError as e:
        if e.code==404 and missing_ok:return None
        raise RuntimeError(f'GitHub API {url} HTTP {e.code}; no unsafe fallback') from e

def git(*args):
    p=subprocess.run(['git',*args],capture_output=True,encoding='utf-8')
    if p.returncode:raise RuntimeError(f'git {args!r}: {p.stderr}')
    return p.stdout.strip()

def detect_source(directory,version):
    """Explicit, fail-closed source-layout identification; no guessing package manifests."""
    if (directory/'Cargo.toml').is_file() and (directory/'src'/'main.rs').is_file():
        text=(directory/'Cargo.toml').read_text(encoding='utf-8')
        found=re.search(r'(?m)^version\s*=\s*"([0-9.]+)"\s*$',text)
        if not found or found.group(1)!=version:
            raise RuntimeError(f'Native Cargo.toml version mismatch for v{version}')
        if not (directory/'src/app/platform/paths.rs').is_file() or not (directory/'src/core/settings_manager/settings_manager.rs').is_file():
            raise RuntimeError('Native RustMusic layout changed: path adapters must be reviewed')
        if 'RUSTMUSIC_DATA_DIR' not in (directory/'src/app/platform/paths.rs').read_text(encoding='utf-8'):
            raise RuntimeError('Native RustMusic portable data override missing')
        locks=['Cargo.lock']; layout='native-rust-karbon'
    elif (directory/'package.json').is_file() and (directory/'src-tauri'/'tauri.conf.json').is_file():
        manifest=json.loads((directory/'package.json').read_text(encoding='utf-8'))
        tauri=json.loads((directory/'src-tauri'/'tauri.conf.json').read_text(encoding='utf-8'))
        if manifest.get('version')!=version or tauri.get('version')!=version:
            raise RuntimeError('Tauri package version differs from verified upstream tag')
        locks=['package-lock.json','src-tauri/Cargo.lock'];layout='tauri-svelte'
    else: raise RuntimeError('Unknown RustMusic source architecture; manual audit required')
    hashes={}
    for name in locks:
        p=directory/name
        if not p.is_file():raise RuntimeError(f'Missing pinned dependency lockfile {name}')
        hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return layout,hashes

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--version',default='latest');a.add_argument('--source',required=True)
    a.add_argument('--revision',default='b1r3');a.add_argument('--evidence',required=True)
    a.add_argument('--engine',choices=['custom-nsis','official','both'],default='custom-nsis')
    args=a.parse_args()
    if args.version=='latest':
        choices=[]
        for page in range(1,6):
            entries=api(f'/releases?per_page=100&page={page}')
            if not isinstance(entries,list):raise RuntimeError('Invalid release list')
            for r in entries:
                tag=r.get('tag_name','');m=STABLE.fullmatch(tag)
                if m and not r.get('draft') and not r.get('prerelease'):
                    choices.append((tuple(int(v or 0) for v in m.groups()),tag))
            if len(entries)<100:break
        if not choices:raise RuntimeError('No published stable upstream release')
        chosen=max(choices)[1]
    else:
        if not STABLE.fullmatch(args.version):raise RuntimeError('Explicit version must be stable numeric semver')
        chosen=args.version if args.version.startswith('v') else 'v'+args.version
        release=api('/releases/tags/'+chosen,True)
        if release is None:
            if api('/git/ref/tags/'+chosen,True) is None:raise RuntimeError('Neither an official GitHub release nor tag exists')
        elif release.get('draft') or release.get('prerelease'):
            raise RuntimeError('The requested version is prerelease/draft')
    src=Path(args.source).resolve()
    if src.exists():raise RuntimeError('Refusing to replace preexisting upstream working directory')
    git('clone','--quiet','--filter=blob:none','--no-checkout','--depth=1',f'https://github.com/{REPO}.git',str(src))
    git('-C',str(src),'fetch','--quiet','--depth=1','origin',f'refs/tags/{chosen}:refs/tags/{chosen}')
    commit=git('-C',str(src),'rev-parse',f'{chosen}^{{commit}}')
    if not re.fullmatch(r'[a-f0-9]{40}',commit):raise RuntimeError('No full upstream source SHA')
    git('-C',str(src),'checkout','--quiet','--detach',commit)
    if git('-C',str(src),'rev-parse','HEAD')!=commit:raise RuntimeError('Wrong checkout commit')
    version=chosen[1:]
    layout,locks=detect_source(src,version)
    revision=args.revision
    if not re.fullmatch(r'[A-Za-z0-9._-]+',revision):raise RuntimeError('Unsafe builder revision')
    release_tag=f'portable-rustmusic-v{version}-g{commit[:8]}-{revision}-{args.engine}'
    own=os.getenv('GITHUB_REPOSITORY'); exists=False
    if own:
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',own):raise RuntimeError('Invalid caller repository')
        exists=api(f'https://api.github.com/repos/{own}/releases/tags/{release_tag}',True) is not None
    identity={'upstream_repository':REPO,'version':version,'upstream_tag':chosen,'commit_sha':commit,
              'source_layout':layout,'dependency_lock_sha256':locks,'builder_revision':revision,
              'builder_commit_sha':os.getenv('GITHUB_SHA',''),'package_revision':revision,'installer_engine':args.engine,
              'release_tag':release_tag,'existing_release':exists,
              'source_kind':'git-tag-from-official-GitHub','source_verified_at_build':'GitHub official git ref + SHA'}
    out=Path(args.evidence);out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(identity,indent=2)+'\n',encoding='utf-8')
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as f:
            for key,value in [('version',version),('tag',chosen),('sha',commit),('layout',layout),
                              ('release_tag',release_tag),('exists',str(exists).lower())]:
                f.write(f'{key}={value}\n')
    print(json.dumps(identity,indent=2))
if __name__=='__main__':
    try:main()
    except Exception as e: print('RESOLUTION FAILED:',e,file=sys.stderr);sys.exit(1)
