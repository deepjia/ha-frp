# Home FRP · 0.2.0 试用版

Home Assistant OS 应用和配套 Linux 服务端。浏览器通过 HTTPS 访问 Caddy，Caddy 按域名转给 Docker 内部的 frps，家里的 frpc 通过校验证书的 TLS 隧道接入。默认仅一条 HA 规则，不启用 NAS、管理面板、主机网络、TUN 或 NET_ADMIN。仅适用于可信内网中的 HTTP 源站。支持 amd64、aarch64 构建，首次安装和服务端构建需要能下载 Docker 镜像和 GitHub Release。

## 客户端版本选择

在 HA 应用配置的「FRP 客户端版本」中选择并保存，重启应用生效。实际版本会显示在启动日志里。

| 选项 | 行为 |
| --- | --- |
| bundled（默认） | 固定使用镜像自带的 frpc 0.72.1，与配套 frps 同版。启动时不查询 GitHub。 |
| latest | 每次启动查询 fatedier/frp 官方稳定发行版，有更高版本才下载。运行中不主动重启。 |

latest 需要能访问 GitHub API 和发行资源。它信任 GitHub 官方仓库的发行元数据，按架构选包并比对 SHA-256，检查版本号和配置语法后才切换。网络不可用或更新失败时，优先使用通过校验且比内置版新的缓存，否则使用内置版。缓存保存在应用私有数据中。

此开关仅更新 frpc。云端 frps 与 HA 应用本身仍需单独升级。配置验证不保证新版本能与现有服务端通信。若升级后连接异常，选回 bundled 并重启。首次部署建议先用 bundled 跑通全链路。

## 1 · 云端准备

先向云厂商确认中国大陆节点的备案、接入备案、端口和服务使用要求。以下仅在满足要求后操作。准备一台有公网 IPv4 的 Linux 主机，装好 Docker Engine、Compose v2、OpenSSL 1.1.1+。以下命令以有 Docker 权限的用户执行。

- DNS 增加一条 A 记录，如 ha.example.com 指向公网 IPv4。没有 IPv6 就不要添加 AAAA。无需 DNS API 密钥。若用 Cloudflare，首次验证请选择「仅 DNS」。
- 云防火墙只为本应用放行 TCP 80、443、7000。家庭出口固定时把 7000 限制为家庭出口 IP。保留自己的 SSH 管理通道。不要开放 8080、8123 或 Docker API。确认 80 和 443 未被其他服务占用。
- 复制整个项目到服务器，进入项目根目录。把示例域名换成实际域名。

```sh
cd server
sh init.sh ha.example.com
docker compose config -q
docker compose up -d --build
docker compose ps
docker compose logs --tail 40 frps caddy
cat private/pair.txt
```

最后一条仅在私人终端执行，勿分享输出。初始化拒绝覆盖旧文件。Caddy 自动签发公网证书，Docker 卷保存续签状态。frps 单独使用本地生成的 730 天证书，设置到期提醒并在到期前轮换。用 `openssl x509 -in private/cert.pem -noout -enddate` 查看日期。加密备份 private 目录和 Caddyfile，切勿公开。改用新服务器时可通过安全渠道恢复备份，更新 DNS 和应用 server 地址。

## 2 · HA 安装

- 本地试用：通过可访问 HA 本地应用目录的文件共享，将 frp-client 整个目录复制为 /addons/frp-client，确保内有 config.yaml。在设置 → 应用 → 应用商店的菜单中检查更新，找到 Home FRP Client，安装。
- GitHub 发布后：将 https://github.com/deepjia/ha-frp 加入应用商店的「仓库」，刷新并安装。两种方式选一种，避免重复启动。该项目属于自定义仓库，不会自动进入默认商店。
- 按[客户端文档](frp-client/DOCS.md)设置端口、令牌、证书和可信代理。先保留 Cloudflared，暂不卸载旧应用。测试时确认走的是新域名和新服务端。

## 3 · 增加服务、维护与回滚

新增服务需要三处配合：DNS 记录、客户端 routes、server/Caddyfile。后者追加独立站点块，例如：

```caddyfile
other.example.com {
    reverse_proxy frps:8080
}
```

在 server 目录执行 `docker compose exec caddy caddy validate --config /etc/caddy/Caddyfile`，成功后执行 `docker compose up -d --force-recreate caddy`。公开域名会暴露服务入口，先核实认证与补丁。无需开放额外公网端口。

- 回滚时停止 HA 应用，在 server 执行 `docker compose down`，保留卷和配置。使用原有入口恢复访问。
- 轮换密钥时，在受保护的新项目副本初始化，安排维护时间替换服务端 private 目录，重建 frps 容器并同步更新 HA 的 token 和 ca_der。不要同时启动两套服务端占用相同端口。
- 升级时核对 [FRP 官方发行说明](https://github.com/fatedier/frp/releases)，修改 Dockerfile 的 VERSION 和两个 Linux 包校验值，同步递增 config.yaml 版本。GitHub Actions 构建两个 amd64 镜像并测试其中的二进制，每月检查上游，仅提示，不自动部署。升级前备份，先升级服务端，再升级 HA。
- 本地测试要求 PATH 中有对应版本的 frpc、frps，另需 Python 3.9+ 和 OpenSSL。运行 `python3 -B tests/smoke.py`。仅绑定回环地址，使用临时证书，验证配置、延迟重连、HTTP 转发和错误证书拒绝。该测试不包含 Caddy、真实 HA 和公网签发。

参考 [HA 应用仓库](https://developers.home-assistant.io/docs/apps/repository/) · [HA HTTP](https://www.home-assistant.io/integrations/http/) · [Caddy HTTPS](https://caddyserver.com/docs/automatic-https)。
