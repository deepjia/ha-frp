"""Run with official frpc and frps on PATH. All listeners are loopback only."""
import base64, contextlib, http.client, http.server, json, os, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'frp-client'))
from start import render

def free():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'home-frp-ok')

with tempfile.TemporaryDirectory() as d, contextlib.ExitStack() as stack:
    p = Path(d)
    for label in ['real','fake']:
        dest = p/label
        dest.mkdir()
        shutil.copy(root/'server/init.sh', dest)
        subprocess.run(['sh',str(dest/'init.sh'),'home.example.com'], check=True, stderr=subprocess.PIPE)
    private = p/'real/private'
    pair = dict(x.split(': ',1) for x in (private/'pair.txt').read_text().splitlines())
    cert = p/'public.pem'
    cert.write_text(ssl.DER_cert_to_PEM_cert(base64.b64decode(pair['ca_der'])))
    control, web = free(), free()
    local = stack.enter_context(http.server.HTTPServer(('127.0.0.1',0), Handler))
    threading.Thread(target=local.serve_forever,daemon=True).start()
    stack.callback(local.shutdown)
    server = p/'frps.toml'
    server.write_text('bindAddr = "127.0.0.1"\nproxyBindAddr = "127.0.0.1"\n'+
        (private/'frps.toml').read_text().replace('/etc/frp',str(private)).replace('= 7000','= '+str(control)).replace('= 8080','= '+str(web)))
    rule = dict(name='ha', domain='home.example.com', host='127.0.0.1',port=local.server_port)
    opts = dict(server='127.0.0.1',port=control,routes=[rule],**pair)
    for bad in [dict(routes=[rule,rule]),dict(token=''),dict(port=0)]:
        try: render({**opts,**bad},cert)
        except ValueError: pass
        else: raise AssertionError(bad)
    client = p/'frpc.json'
    client.write_text(json.dumps(render(opts,cert)))
    def run(name,path):
        subprocess.run([name,'verify','-c',str(path)],check=True)
        proc = subprocess.Popen([name,'-c',str(path)],stdout=subprocess.DEVNULL,stderr=subprocess.STDOUT)
        stack.callback(proc.wait,timeout=5)
        stack.callback(proc.terminate)
        return proc
    cli = run('frpc',client)
    time.sleep(2)
    srv = run('frps',server)
    for i in range(30):
        assert cli.poll() is None and srv.poll() is None
        c = http.client.HTTPConnection('127.0.0.1',web,timeout=2)
        try:
            c.request('GET','/',headers={'Host':rule['domain']})
            if c.getresponse().read()==b'home-frp-ok': break
        except OSError: pass
        finally: c.close()
        time.sleep(1)
    else: raise AssertionError('no HTTP response')
    bad = render(opts,p/'fake/private/cert.pem')
    bad['loginFailExit'] = True
    client.write_text(json.dumps(bad))
    result = subprocess.run(['frpc','-c',str(client)],capture_output=True,timeout=10)
    assert result.returncode and b'x509' in result.stdout+result.stderr
    print('PASS: config, delayed server, HTTP round trip, invalid certificate rejected')
