FROM alpine:3.22 AS download
ARG VERSION=0.72.1
RUN set -eu; case "$(uname -m)" in \
 x86_64) arch=amd64; sum=2cd1ea94ad059d457d52a74a5346fa7807ed196187405e834f5547df20ee4394 ;; \
 aarch64) arch=arm64; sum=3e871c34999cc25a20078fe3ccd3e58c6bdd339abe7a07320c5431cb08f0ce2d ;; \
 *) exit 1 ;; esac; \
 name=frp_${VERSION}_linux_${arch}; \
 wget -O /tmp/frp.tgz "https://github.com/fatedier/frp/releases/download/v${VERSION}/$name.tar.gz"; \
 echo "$sum  /tmp/frp.tgz" | sha256sum -c -; \
 tar -xzf /tmp/frp.tgz --strip-components=1 -C /usr/local/bin "$name/frpc" "$name/frps"
FROM alpine:3.22 AS server
COPY --from=download /usr/local/bin/frps /usr/local/bin/frps
ENTRYPOINT ["frps","-c","/etc/frp/frps.toml"]
FROM python:3.13-alpine AS client
COPY --from=download /usr/local/bin/frpc /usr/local/bin/frpc
COPY start.py updater.py /
CMD ["python3","-B","/start.py"]
