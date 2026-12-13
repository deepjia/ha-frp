<p align="center">
  <img src="docs/home-frp.svg" alt="Home FRP" width="104" height="104" />
</p>
<h1 align="center">Home FRP Client · 家庭服务远程访问</h1>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdeepjia%2Fha-frp"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="① 添加应用仓库 · Add app repository" /></a>
  &nbsp;
  <a href="https://my.home-assistant.io/redirect/supervisor_addon/?addon=338a3707_home_frpc"><img src="https://my.home-assistant.io/badges/supervisor_addon.svg" alt="② 打开 Home FRP Client · Show app" /></a>
</p>

通过自己的服务器和域名，用 HTTPS 远程访问 Home Assistant。应用支持多个内网 HTTP 服务，每个服务可单独设置域名。通过 **Home Assistant 应用商店**安装，无需 HACS。

Access Home Assistant and other local HTTP services over HTTPS using your own server and domain. Install from the **Home Assistant app store**. No HACS required.

## 快速安装 · Quick start

1. **[添加应用仓库](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdeepjia%2Fha-frp)**，在 Home Assistant 中确认添加。首次使用 My Home Assistant 时，填写平时能打开 HA 的地址。
2. 等仓库加载完成，**[打开 Home FRP Client](https://my.home-assistant.io/redirect/supervisor_addon/?addon=338a3707_home_frpc)**，点「安装」。**服务器还没准备好，可以先装好，暂不启动。**
3. [部署服务端](server/README.md) → [填写客户端配置](frp-client/DOCS.md) → 保存并启动。先用默认的 `bundled` 版本测试。

**English** · Use the first button to add the repository and confirm in Home Assistant. Once loaded, use the second button to open **Home FRP Client** and select **Install**. You can leave it stopped until the server is ready.

<details>
<summary>按钮打不开、找不到应用？手动安装 · Manual installation</summary>

在 **设置 → 应用 → 应用商店（安装应用）→ 右上角菜单 → 仓库** 中添加以下地址。复制时保留原样，末尾不加斜杠。

```text
https://github.com/deepjia/ha-frp
```

返回商店，点菜单中的「检查更新」，搜索 **Home FRP Client**。已添加过仓库可直接搜索，无需重复添加。若安装失败，请检查 Supervisor 日志和 HA 到 Docker Hub、GitHub Releases 的连接。

In **Settings → Apps → App store → ⋮ → Repositories**, add the URL above. Check for updates and search for **Home FRP Client**.

也可将仓库中的 `frp-client` 复制到 HA 的 `/addons/frp-client` 目录，再检查更新。请选择一种安装方式，避免重复启动。

</details>

## 安装前确认 · Requirements

| 项目 · Item | 说明 · Details |
| --- | --- |
| 系统 · System | Home Assistant OS，需有应用商店和管理员权限 · App store and administrator access required |
| 架构 · Architecture | amd64 / aarch64 · amd64 已通过构建测试，aarch64 尚未实测 |
| 云端 · Server | 公网 Linux 主机、域名和 Docker Compose · Public Linux host, domain and Docker Compose |
| 访问方式 · Access | 浏览器 HTTPS → Caddy → frps → 加密隧道 → frpc → 内网 HTTP 服务 |
| 验证范围 · Tests | 已测试镜像构建、回环转发和证书拒绝。HA 真机安装和公网访问待验证。 |

## 首次配置 · First setup

在应用的「配置」页填写以下内容。服务端的 `private/pair.txt` 含有密钥，请勿公开。

| 字段 · Field | 填写内容 · Value |
| --- | --- |
| `server` / `port` | 云服务器公网 IP 或直连主机名，默认端口 `7000` · Direct server address and port |
| `token` / `ca_der` | 分别复制配对文件中的两个值 · Copy both values from the pairing file |
| `routes` | 第一条规则可用 `ha`、`ha.example.com`、`homeassistant` 和实际 HTTP 端口。替换示例域名，核实端口是 `80`、`8123` 或自定义值。 |
| `channel` | 默认 `bundled`，也可选择 `latest` · Bundled or latest stable client |

保存并启动后，确认日志显示登录和代理启动成功。关闭手机 Wi-Fi，验证 HTTPS 登录和实时状态，再开启「开机启动」。如遇 HTTP 400，请先看[可信代理与排错说明](frp-client/DOCS.md)。

Save and start the app. Verify login and live updates over mobile data before enabling **Start on boot**.

## 客户端版本选择

在 HA 应用配置的「FRP 客户端版本」中选择并保存，重启应用生效。实际版本会显示在启动日志里。

| 选项 | 行为 |
| --- | --- |
| bundled（默认） | 固定使用镜像自带的 frpc 0.72.1，与配套 frps 同版。启动时不查询 GitHub。 |
| latest | 每次启动查询 fatedier/frp 官方稳定发行版，有更高版本才下载。运行中不主动重启。 |

latest 需要能访问 GitHub API 和发行资源。它信任 GitHub 官方仓库的发行元数据，按架构选包并比对 SHA-256，检查版本号和配置语法后才切换。网络不可用或更新失败时，优先使用通过校验且比内置版新的缓存，否则使用内置版。缓存保存在应用私有数据中。

此开关仅更新 frpc。云端 frps 与 HA 应用本身仍需单独升级。配置验证不保证新版本能与现有服务端通信。若升级后连接异常，选回 bundled 并重启。首次部署建议先用 bundled 跑通全链路。

[服务端部署、升级与回滚](server/README.md) · [客户端配置与排错](frp-client/DOCS.md) · [更新记录](frp-client/CHANGELOG.md) · [自动化测试](https://github.com/deepjia/ha-frp/actions)
