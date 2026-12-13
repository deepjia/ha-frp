"""Select a verified frpc at startup. Never overwrite the image binary."""
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

BUNDLED = Path('/usr/local/bin/frpc')
API = 'https://api.github.com/repos/fatedier/frp/releases/latest'
LIMIT = 64 * 1024 * 1024

def check(condition):
    if not condition:
        raise ValueError('unexpected release or binary')

def version(s):
    check(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', s))
    return tuple(map(int, s.split('.')))

def fetch(url, maximum):
    request = urllib.request.Request(url, headers={'User-Agent':'Home-FRP-Client'})
    with urllib.request.urlopen(request, timeout=12) as response:
        check(response.geturl().startswith('https://'))
        data = response.read(maximum + 1)
        check(len(data) <= maximum)
        return data

def asset(info, arch):
    tag = info['tag_name']
    check(info['draft'] is False and info['prerelease'] is False and tag.startswith('v'))
    ver = tag[1:]
    version(ver)
    name = f'frp_{ver}_linux_{arch}.tar.gz'
    item, = [a for a in info['assets'] if a['name'] == name]
    url = f'https://github.com/fatedier/frp/releases/download/{tag}/{name}'
    check(item['browser_download_url'] == url and re.fullmatch(r'sha256:[a-f0-9]{64}', item['digest']))
    return ver, url, item['digest'][7:]

def unpack(data, digest, ver, arch):
    check(hashlib.sha256(data).hexdigest() == digest)
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
        member = archive.getmember(f'frp_{ver}_linux_{arch}/frpc')
        check(member.isfile() and 0 < member.size <= LIMIT)
        return archive.extractfile(member).read()

def probe(path, config):
    def run(*args):
        return subprocess.run([str(path),*args], capture_output=True, check=True, timeout=10).stdout
    ver = run('--version').decode().strip()
    version(ver)
    run('verify','-c',str(config))
    return ver

def choose(channel, config, cache=Path('/data/frpc-cache')):
    current = BUNDLED
    ver = probe(current,config)
    if channel == 'latest':
        try:
            arch = {'x86_64':'amd64','aarch64':'arm64'}[platform.machine()]
            cache.mkdir(mode=0o700, exist_ok=True)
            try:
                meta = json.loads((cache/'current.json').read_text())
                cached = meta['version']
                if version(cached) > version(ver):
                    path = cache/('frpc-'+cached)
                    check(hashlib.sha256(path.read_bytes()).hexdigest() == meta['sha256'])
                    check(probe(path,config) == cached)
                    current, ver = path, cached
            except FileNotFoundError:
                pass
            except Exception:
                print('缓存校验失败，忽略缓存。',flush=True)
            new, url, digest = asset(json.loads(fetch(API,2**20)),arch)
            if version(new) > version(ver):
                binary = unpack(fetch(url,LIMIT),digest,new,arch)
                with tempfile.TemporaryDirectory(dir=cache) as tmp:
                    candidate = Path(tmp)/'frpc'
                    candidate.write_bytes(binary)
                    candidate.chmod(0o700)
                    check(probe(candidate,config) == new)
                    target = cache/('frpc-'+new)
                    record = Path(tmp)/'record'
                    record.write_text(json.dumps(dict(version=new,sha256=hashlib.sha256(binary).hexdigest())))
                    os.replace(candidate,target)
                    os.replace(record,cache/'current.json')
                    old, current, ver = current, target, new
                    if old != BUNDLED:
                        old.unlink(missing_ok=True)
        except Exception as exc:
            print(f'官方版本检查或安装失败 ({type(exc).__name__})，继续使用已验证版本。',flush=True)
    print(f'frpc {ver} ({ "bundled" if current == BUNDLED else "cache" })',flush=True)
    return str(current)
