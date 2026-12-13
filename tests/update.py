import hashlib, io, json, sys, tarfile, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'frp-client'))
import updater as u

def release(ver):
    buf = io.BytesIO()
    name = f'frp_{ver}_linux_amd64'
    with tarfile.open(fileobj=buf,mode='w:gz') as a:
        file = tarfile.TarInfo(name+'/frpc')
        file.size = len(ver)
        a.addfile(file,io.BytesIO(ver.encode()))
    data = buf.getvalue()
    item = dict(name=name+'.tar.gz',digest='sha256:'+hashlib.sha256(data).hexdigest(),
        browser_download_url=f'https://github.com/fatedier/frp/releases/download/v{ver}/{name}.tar.gz')
    return dict(tag_name='v'+ver,draft=False,prerelease=False,assets=[item]), data

with tempfile.TemporaryDirectory() as d, patch.object(u.platform,'machine',return_value='x86_64'), \
     patch.object(u,'fetch') as get, patch.object(u,'probe',side_effect=lambda p,c: p.read_text()):
    cache = Path(d)
    u.BUNDLED = cache/'base'
    u.BUNDLED.write_text('0.72.1')
    def pick(channel='latest'):
        return Path(u.choose(channel,None,cache))
    assert pick('bundled') == u.BUNDLED
    get.assert_not_called()
    info,data = release('0.73.0')
    get.side_effect = [json.dumps(info),data]
    chosen = pick()
    assert chosen.read_text() == '0.73.0'
    get.side_effect = OSError()
    assert pick() == chosen
    info,data = release('0.74.0')
    get.side_effect = [json.dumps(info),data+b'x']
    assert pick() == chosen
    info['prerelease'] = True
    get.side_effect = [json.dumps(info),data]
    assert pick() == chosen
    assert pick('bundled') == u.BUNDLED
    chosen.write_text('corrupt')
    get.side_effect = OSError()
    assert pick() == u.BUNDLED
    print('PASS: offline, upgrade, digest, prerelease, rollback, corrupt cache')
