#!/usr/bin/env python3
"""Install the checksum-validated official Rust toolchain into this cloud workspace."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import os, subprocess, tomllib
ROOT=Path(os.environ.get("XC3_CLOUD_ENV", str(Path(__file__).resolve().parents[2]/".xc3-cloud"))).resolve()
CACHE=ROOT/'cache'/'rust'; CACHE.mkdir(parents=True,exist_ok=True)
PREFIX=ROOT/'rust'; PREFIX.mkdir(exist_ok=True)
VERSION='1.99.1'; TARGET='x86_64-unknown-linux-gnu'
BASE=f'https://static.rust-lang.org/dist/channel-rust-{VERSION}.toml'

def fetch(url, file):
    if not file.exists():
        tmp=file.with_suffix(file.suffix+'.partial')
        subprocess.run(['curl','-fsSL','--max-time','180','--retry','1',url,'-o',str(tmp)],check=True)
        tmp.replace(file)
    return file

def digest(p):
    h=sha256()
    with p.open('rb') as f:
        for data in iter(lambda:f.read(1<<20),b''): h.update(data)
    return h.hexdigest()

manifest=fetch(BASE,CACHE/'channel.toml')
expected=fetch(BASE+'.sha256',CACHE/'channel.toml.sha256').read_text().split()[0]
assert digest(manifest)==expected, 'Rust manifest checksum mismatch'
m=tomllib.loads(manifest.read_text())
assert m['pkg']['rustc']['version'].startswith(VERSION+' ')

def get_component(name):
    t=m['pkg'][name]['target'][TARGET]; assert t['available']
    path=fetch(t['xz_url'],CACHE/t['xz_url'].split('/')[-1])
    assert digest(path)==t['xz_hash'], f'Checksum mismatch: {path.name}'
    print(f'Verified {path.name}',flush=True)
    return path
with ThreadPoolExecutor(max_workers=4) as pool:
    paths=list(pool.map(get_component, ['rustc','rust-std','cargo','rustfmt-preview']))
for path in paths:
    folder=CACHE/path.name.removesuffix('.tar.xz')
    if not (folder/'install.sh').is_file():
        subprocess.run(['tar','-xJf',str(path),'-C',str(CACHE)],check=True)
    subprocess.run(['sh',str(folder/'install.sh'),'--prefix='+str(PREFIX),'--disable-ldconfig'],cwd=folder,check=True)
for exe in ['rustc','cargo','rustfmt']:
    subprocess.run([str(PREFIX/'bin'/exe),'--version'],check=True)
