import base64
import json
import os
from pathlib import Path
import re
import ssl
from updater import choose
import sys

def require(ok, field):
    if not ok:
        raise ValueError(field)

def hostname(s):
    require(isinstance(s, str) and 0 < len(s) <= 253 and
            all(re.fullmatch(r'[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?', x)
                for x in s.split('.')), '主机名或域名')
    return s.lower()

def port(p):
    require(type(p) is int and 1 <= p <= 65535, '端口')
    return p

def render(o, cert):
    require(re.fullmatch('[0-9a-fA-F]{64}', o['token']), '令牌格式')
    proxies = []
    names, domains = set(), set()
    require(o['routes'], '至少需要一条规则')
    for rule in o['routes']:
        name, domain = rule['name'], hostname(rule['domain'])
        require(re.fullmatch('[a-zA-Z0-9_-]{1,48}', name) and name not in names, '规则名称重复或格式错误')
        require('.' in domain and domain not in domains, '外部域名重复或格式错误')
        names.add(name)
        domains.add(domain)
        proxies.append(dict(name=name, type='http', customDomains=[domain],
                            localIP=hostname(rule['host']), localPort=port(rule['port'])))
    return dict(serverAddr=hostname(o['server']), serverPort=port(o['port']),
                loginFailExit=False, auth=dict(method='token', token=o['token']),
                transport=dict(tls=dict(enable=True, trustedCaFile=str(cert), serverName='frps.internal')),
                proxies=proxies)

def main():
    os.umask(0o077)
    folder = Path('/run/home-frp')
    folder.mkdir(mode=0o700, exist_ok=True)
    path, cert = folder/'client.json', folder/'ca.pem'
    try:
        opts = json.loads(Path('/data/options.json').read_text())
        cfg = render(opts, cert)
        pem = ssl.DER_cert_to_PEM_cert(base64.b64decode(opts['ca_der'].strip(), validate=True))
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=pem)
        cert.write_text(pem)
        path.write_text(json.dumps(cfg))
    except (TypeError, KeyError, ValueError, ssl.SSLError) as e:
        reason = str(e) if type(e) is ValueError else '请检查字段及服务端证书'
        sys.exit('配置无效：' + reason)
    try:
        binary = choose(opts.get('channel','bundled'), path)
    except Exception:
        sys.exit('内置 FRP 校验失败，请检查配置与版本。')
    print('配置校验通过，正在连接服务端。连接失败时将自动重试。', flush=True)
    os.execv(binary, [binary,'-c',str(path)])

if __name__ == '__main__':
    main()
