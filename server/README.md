# 部署服务端 · frps + Caddy

先向云厂商确认中国大陆节点的备案、接入备案、端口和服务使用要求。以下仅在满足要求后操作。准备一台有公网 IPv4 的 Linux 主机，装好 Git、Docker Engine、Compose v2、OpenSSL 1.1.1+。以下命令以有 Docker 权限的用户执行。

- DNS 增加一条 A 记录，如 ha.example.com 指向公网 IPv4。没有 IPv6 就不要添加 AAAA。无需 DNS API 密钥。若用 Cloudflare，首次验证请选择「仅 DNS」。
- 云防火墙只为本应用放行 TCP 80、443、7000。家庭出口固定时把 7000 限制为家庭出口 IP。保留自己的 SSH 管理通道。不要开放 8080、8123 或 Docker API。确认 80 和 443 未被其他服务占用。
- 首次部署可按下方命令下载完整仓库。把示例域名换成实际域名。

```sh
git clone https://github.com/deepjia/ha-frp.git
cd ha-frp/server
sh init.sh ha.example.com
docker compose config -q
docker compose up -d --build
docker compose ps
docker compose logs --tail 40 frps caddy
cat private/pair.txt
```

最后一条仅在私人终端执行，勿分享输出。初始化拒绝覆盖旧文件。Caddy 自动签发公网证书，Docker 卷保存续签状态。frps 单独使用本地生成的 730 天证书，设置到期提醒并在到期前轮换。用 `openssl x509 -in private/cert.pem -noout -enddate` 查看日期。加密备份 private 目录和 Caddyfile，切勿公开。改用新服务器时可通过安全渠道恢复备份，更新 DNS 和应用 server 地址。


下一步：[配置 Home FRP Client](../frp-client/DOCS.md) · [返回安装页](../README.md)

## 增加服务、维护与回滚

新增服务需要三处配合：DNS 记录、客户端 routes、server/Caddyfile。后者追加独立站点块，例如：

```caddyfile
other.example.com {
    reverse_proxy frps:8080
}
```

在仓库的 server 目录执行 `docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile`，成功后执行 `docker compose up -d --force-recreate caddy`。公开域名会暴露服务入口，先核实认证与补丁。无需开放额外公网端口。

- 回滚时停止 HA 应用，在 server 执行 `docker compose down`，保留卷和配置。使用原有入口恢复访问。
- 轮换密钥时，在受保护的新项目副本初始化，安排维护时间替换服务端 private 目录，重建 frps 容器并同步更新 HA 的 token 和 ca_der。不要同时启动两套服务端占用相同端口。
- 升级时核对 [FRP 官方发行说明](https://github.com/fatedier/frp/releases)，修改 Dockerfile 的 VERSION 和两个 Linux 包校验值，同步递增 config.yaml 版本。GitHub Actions 构建两个 amd64 镜像并测试其中的二进制，每月检查上游，仅提示，不自动部署。升级前备份，先升级服务端，再升级 HA。
- 本地测试要求 PATH 中有对应版本的 frpc、frps，另需 Python 3.9+ 和 OpenSSL。在仓库根目录运行 `python3 -B tests/smoke.py`。仅绑定回环地址，使用临时证书，验证配置、延迟重连、HTTP 转发和错误证书拒绝。该测试不包含 Caddy、真实 HA 和公网签发。

参考 [HA 应用仓库](https://developers.home-assistant.io/docs/apps/repository/) · [HA HTTP](https://www.home-assistant.io/integrations/http/) · [Caddy HTTPS](https://caddyserver.com/docs/automatic-https)。
