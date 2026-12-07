#!/usr/bin/env python3
"""Record effective Cargo.lock after official native-Rust build procedure.
Upstream releases intentionally do not use --locked; transparent evidence matters.
"""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--identity',required=True)
a=p.parse_args();root=Path(a.source);identity=Path(a.identity)
data=json.loads(identity.read_text(encoding='utf-8'))
assert data.get('source_layout')=='native-rust-karbon'
lock=root/'Cargo.lock';assert lock.is_file()
actual=hashlib.sha256(lock.read_bytes()).hexdigest()
data['effective_dependency_lock_sha256']={'Cargo.lock':actual}
data['dependency_lock_was_updated_by_upstream_build']=actual!=data['dependency_lock_sha256']['Cargo.lock']
identity.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
print('Cargo.lock recorded, effective_sha256:',actual)
print('Changed from tagged source:',data['dependency_lock_was_updated_by_upstream_build'])
