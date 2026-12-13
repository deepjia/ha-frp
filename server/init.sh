#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
domain=${1:-}
printf '%s\n' "$domain" | grep -Eq '^([a-z0-9][a-z0-9-]*\.)+[a-z]{2,63}$' && ! printf '%s' "$domain" | grep -q '[^a-z0-9.-]' || { echo '用法: sh init.sh ha.yourdomain.com'; exit 1; }
[ ! -e Caddyfile ] && mkdir private || { echo '已有配置，未覆盖'; exit 1; }
openssl req -x509 -newkey rsa:3072 -nodes -days 730 -sha256 -subj /CN=frps.internal \
  -addext 'subjectAltName=DNS:frps.internal' -addext 'basicConstraints=critical,CA:TRUE' \
  -keyout private/key.pem -out private/cert.pem
token=$(openssl rand -hex 32)
cat > private/frps.toml <<CONFIG
bindPort = 7000
vhostHTTPPort = 8080
auth.method = "token"
auth.token = "$token"
transport.tls.force = true
transport.tls.certFile = "/etc/frp/cert.pem"
transport.tls.keyFile = "/etc/frp/key.pem"
CONFIG
printf '%s {\n    reverse_proxy frps:8080\n}\n' "$domain" > Caddyfile
printf 'token: %s\nca_der: ' "$token" > private/pair.txt
openssl x509 -in private/cert.pem -outform DER -out private/cert.der
openssl base64 -A -in private/cert.der >> private/pair.txt
echo >> private/pair.txt
echo '在可信终端查看 private/pair.txt，勿上传或粘贴到聊天中。'
