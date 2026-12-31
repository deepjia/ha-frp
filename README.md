<p align="center">
  <img src="docs/home-frp.svg" alt="Home FRP" width="104" height="104" />
</p>
<h1 align="center">Home FRP Client</h1>

<p align="center"><a href="README.zh-CN.md">中文说明</a></p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdeepjia%2Fha-frp"><img src="https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg" alt="Add app repository" /></a>
  &nbsp;
  <a href="https://my.home-assistant.io/redirect/supervisor_addon/?addon=338a3707_home_frpc"><img src="https://my.home-assistant.io/badges/supervisor_addon.svg" alt="Open Home FRP Client" /></a>
</p>

Access Home Assistant and other local HTTP services over HTTPS using your own server and domain. Each service can have its own hostname. Install Home FRP Client from the **Home Assistant app store**. No HACS required.

## Quick start

1. **[Add the app repository](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdeepjia%2Fha-frp)** and confirm in Home Assistant. If this is your first time using My Home Assistant, enter the URL you normally use to reach your instance.
2. Once the repository loads, **[open Home FRP Client](https://my.home-assistant.io/redirect/supervisor_addon/?addon=338a3707_home_frpc)** and select **Install**. Leave the app stopped until the server is ready.
3. [Set up the server](server/README.md), then [configure the client](frp-client/DOCS.md). Save and start the app. Use the default `bundled` version for the first test.

<details>
<summary>Manual installation if the buttons do not work or the app is missing</summary>

Go to **Settings → Apps → App store → ⋮ → Repositories** and add the following URL without a trailing slash.

```text
https://github.com/deepjia/ha-frp
```

Return to the app store, select **Check for updates** and search for **Home FRP Client**. If you already added the repository, skip straight to the search. If installation fails, check the Supervisor logs and verify that Home Assistant can reach Docker Hub and GitHub Releases.

Alternatively, copy the `frp-client` directory from this repository to `/addons/frp-client` on your Home Assistant system and check for updates. Use only one installation method to avoid running duplicate clients.

</details>

## Requirements

| Item | Details |
| --- | --- |
| System | Home Assistant OS with access to the app store and administrator privileges |
| Architecture | amd64 and aarch64. The amd64 build was tested. The aarch64 build is unverified. |
| Server | A public Linux host, a domain name and Docker Compose |
| Traffic path | Browser over HTTPS → Caddy → frps → encrypted tunnel → frpc → local HTTP service |
| Test coverage | Image builds, loopback forwarding and certificate rejection have been tested. Installation on physical Home Assistant hardware and access over the public internet remain unverified. |

## First setup

Enter the following values on the app’s **Configuration** tab. Keep the server’s `private/pair.txt` file private. It contains secrets.

| Field | Value |
| --- | --- |
| `server` / `port` | The server’s public IP address or a hostname that resolves directly to it. The default port is `7000`. |
| `token` / `ca_der` | Copy the corresponding values from the pairing file. |
| `routes` | For the first route, use `ha`, `ha.example.com`, `homeassistant` and the actual local HTTP port. Replace the example domain and check whether the port is `80`, `8123` or a custom value. |
| `channel` | Use `bundled` (default) or `latest`. |

Save and start the app. Check the logs for a successful login and proxy startup. Turn off Wi-Fi on your phone and verify HTTPS login and live updates over mobile data before enabling **Start on boot**. For HTTP 400 errors, see [trusted proxies and troubleshooting](frp-client/DOCS.md).

## Choose the client version

Select the FRP client version in the app configuration, save and restart the app. The startup log shows which version is running.

| Channel | Behavior |
| --- | --- |
| `bundled` (default) | Uses frpc 0.72.1 from the image, matching the included frps version. It skips GitHub checks at startup. |
| `latest` | Checks the official stable releases of fatedier/frp at startup and downloads a newer version if available. The app does not restart itself to update while running. |

The `latest` channel requires access to the GitHub API and release assets. It relies on release metadata from the official repository, selects the package for your architecture and verifies its SHA-256 checksum. It checks the version and configuration syntax before switching. If the network is unavailable or an update fails, the app uses a verified cached version newer than the bundled client when available. Otherwise it falls back to the bundled client. The cache lives in the app’s private data directory.

This setting updates only frpc. Update the server’s frps and the Home Assistant app separately. A valid configuration does not guarantee compatibility with your server. If the connection fails after an upgrade, switch back to `bundled` and restart. For a first deployment, verify the full connection with `bundled` before trying `latest`.

[Server deployment, upgrades and rollback](server/README.md) · [Client setup and troubleshooting](frp-client/DOCS.md) · [Changelog](frp-client/CHANGELOG.md) · [Automated tests](https://github.com/deepjia/ha-frp/actions)
