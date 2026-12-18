<div align="center">

<p><img src="docs/assets/logomark.png" alt="Mailu LD" height="180px"></p>

<h1><a href="https://github.com/LastDreamTeam/Mailu_LDVersion">Mailu LDVersion</a></h1>

**简体中文 · LD 定制版**　|　[English · 上游原文](README.en.md)

**基于 Docker 容器的简洁、全功能开源自托管邮件服务器。**<br>
默认简体中文界面与 100% 汉化管理后台，支持多域名托管、Passkey、OAuth2、反垃圾与 Webmail，数据完全保存在自己的服务器。

[LD 版差异](#ld-版有什么不同) · [核心功能](#核心功能) · [构建与部署](#构建与部署) · [升级与回退](#升级与回退) · [更新渠道与配置](#更新渠道与配置)

[![许可证 MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE.md)
[![上游 Mailu](https://img.shields.io/badge/上游-Mailu%2FMailu-345374)](https://github.com/Mailu/Mailu)

</div>

## LD 版有什么不同

本仓库由 LastDreamTeam 基于 [Mailu/Mailu](https://github.com/Mailu/Mailu) 维护，保留 Mailu 原生架构、安全机制与 MIT 许可，重点补充中文本地化体验与独立更新渠道：

- **默认使用简体中文**：管理后台、登录页以及内置 Roundcube / SnappyMail Webmail 首次访问均默认简体中文。右上角语言菜单可随时切换为其他语言（如繁體中文、English），已选语言保存在会话中；如需恢复按浏览器 `Accept-Language` 自动协商，可在 `mailu.env` 设置 `LD_LOCALE_FOLLOW_BROWSER=true`。
- **完整补齐管理后台中文译文**：在 Mailu 原生 `zh` 词条基础上补全全部 574 / 574 条界面与提示译文（涵盖通行密钥 Passkey、OAuth2 客户端授权、Thunderbird 扩展、OpenPGP WKD、隔离区、反垃圾映射与匿名别名等）。
- **`main_ld` 更新检查渠道**：全局管理员可在后台左侧「管理 → 版本与更新」（`/admin/update`）查看当前运行版本与 `main_ld` 分支 [`ld-release.json`](ld-release.json) 的最新发行信息，支持手动「立即检查更新」；可通过 `LD_UPDATE_CHECK=off` 关闭自动检查。

| 分支 / 入口 | 说明 |
| --- | --- |
| [`main_ld`](https://github.com/LastDreamTeam/Mailu_LDVersion/tree/main_ld) | **默认主分支**。承载简体中文默认配置、完整汉化、更新检查与 LD 发行维护。 |
| [`main`](https://github.com/LastDreamTeam/Mailu_LDVersion/tree/main) / [`master`](https://github.com/LastDreamTeam/Mailu_LDVersion/tree/master) | 定时与上游 [Mailu/Mailu](https://github.com/Mailu/Mailu) `master` 快进同步，不混入 LD 改动。 |
| [LD 发行页](https://github.com/LastDreamTeam/Mailu_LDVersion/releases) | 查看各次 LD 版本发布记录与升级说明。 |

## 核心功能

- **标准邮件服务**：支持 IMAP/IMAPS、POP3/POP3S、SMTP 与 Submission，并提供客户端自动配置（Autoconfig / Autodiscover）。
- **高级邮件能力**：单域名与多域名托管、别名、域名别名、自定义中继路由、附件全文检索、IMAP METADATA、Sieve 服务端过滤规则。
- **Web 访问**：内置统一管理后台（Admin UI）及 Roundcube / SnappyMail 网页邮箱，默认简体中文。
- **用户自助功能**：自动回复、自动转发、代收外部邮箱（Fetchmail）、独立客户端认证令牌、匿名别名、OpenPGP WKD 公钥发布、Passkey 登录。
- **现代客户端认证**：支持 OAuth 2.0 授权与可撤销会话，并在 `/admin/client` 提供实例专属 Thunderbird OAuth2 扩展下载。
- **安全与反垃圾**：强制 TLS、DANE、MTA-STS、Let's Encrypt、出站 DKIM（RSA / Ed25519）、Rspamd 反垃圾（自动学习、灰名单、SPF/DKIM/DMARC 校验）、隔离区管理及 Snuffleupagus PHP 加固。

![管理后台域名视图](docs/assets/screenshots/domains.png)

## 构建与部署

### 前置条件

- Linux 服务器（推荐 Debian / Ubuntu），已安装 Docker Engine 与 Docker Compose v2 / `docker buildx`。
- 已配置邮件域名的 DNS 记录（`A`、`MX`、`SPF`、`DKIM`、`DMARC`）并放行必要邮件端口（`25`、`465`、`587`、`993` 等；若由宿主机 Nginx/HestiaCP 终止 HTTPS，可将 `front` 80 端口仅绑定到 `127.0.0.1` 并使用 `TLS_FLAVOR=mail`）。

### 从 `main_ld` 构建 LD 镜像

```bash
git clone --branch main_ld https://github.com/LastDreamTeam/Mailu_LDVersion.git
cd Mailu_LDVersion

DOCKER_ORG=mailu-ld \
MAILU_VERSION=ld-2026.12.18.1 \
PINNED_MAILU_VERSION=ld-2026.12.18.1 \
PINNED_LABEL_VERSION=master+ld.20261218.1 \
docker buildx bake -f tests/build.hcl --load \
  admin antispam front imap smtp webmail resolver
```

构建完成后，在你的部署目录 `docker-compose.yml` 中将对应镜像指向 `mailu-ld/<service>:ld-2026.12.18.1`（`nginx`、`admin`、`dovecot`、`postfix`、`rspamd`、`webmail`、`unbound`），并配合 `mailu.env` 启动：

```bash
docker compose up -d
docker compose ps
```

### 验证启动与中文默认效果

1. 确认所有容器处于 `healthy` / `running` 状态：`docker compose ps`。
2. 浏览器访问管理后台登录页 `/sso/login`（无旧会话时默认显示简体中文）。
3. 全局管理员登录后访问 `/admin/update`，确认当前版本与 `main_ld` 更新渠道状态正常。
4. 登录 Webmail（Roundcube / SnappyMail）核对默认中文界面与收发信功能。

## 更新渠道与配置

LD 版新增的可选环境变量（均可在 `mailu.env` 中覆盖）：

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `BABEL_DEFAULT_LOCALE` | `zh` | 管理后台与登录页默认语言。 |
| `LD_LOCALE_FOLLOW_BROWSER` | `false` | 设为 `true` 时恢复按浏览器 `Accept-Language` 自动选择语言。 |
| `DEFAULT_LANGUAGE` | `zh_CN` | Roundcube 默认界面语言（不覆盖用户已保存的个人语言设置）。 |
| `DEFAULT_LANGUAGE_SNAPPYMAIL` | `zh` | SnappyMail 默认界面语言。 |
| `LD_UPDATE_CHECK` | `true` | 是否启用后台更新检查，设为 `off` 或 `false` 可关闭。 |
| `LD_UPDATE_CHANNEL` | `main_ld` | 更新检查跟踪分支名。 |
| `LD_UPDATE_MANIFEST_URL` | `https://raw.githubusercontent.com/LastDreamTeam/Mailu_LDVersion/main_ld/ld-release.json` | 更新清单 HTTPS 地址。 |
| `LD_UPDATE_CHECK_INTERVAL` | `86400` | 自动检查缓存周期（秒）。 |
| `LD_DISABLE_PWNED_CHECK` | `false` | 设为 `true` 时关闭弱密码/泄露密码拦截（默认保持上游安全策略开启）。 |

## 升级与回退

从旧版 Mailu（如 `2024.06`）升级到当前 `main_ld` 时，请务必遵守以下安全步骤：

1. **先完整备份**：先备份 `docker-compose.yml`、`mailu.env`、`overrides/`、`data/main.db`、`dkim/`、`mail/`、`webmail/`、`certs/` 与 `filter/`，切勿在升级过程中执行 `docker compose down -v`。
2. **核对 Compose 挂载变化**：
   - `webmail` 覆盖目录新路径为 `/roundcube-overrides:ro` 与 `/snappymail-overrides:ro`（同时兼容旧的 `/overrides:ro`）。
   - `imap`（Dovecot）建议添加 `tmpfs: ["/mail/usr:rw,nosuid,nodev,exec,size=128m"]`，`smtp`（Postfix）建议添加 `tmpfs: ["/queue/pid"]`。
   - 若旧部署曾直接挂载宿主机 `utils.py` 覆盖 `/app/mailu/utils.py`，升级前务必移除该挂载，改用 `mailu.env` 对应配置项。
3. **验证数据库迁移**：`admin` 启动时会自动通过 Alembic 升级 `data/main.db`（从 `2024.06` 的 `0ba45693748d` 线性迁移至最新结构）。升级后请检查 `docker compose logs admin`、Webmail、REST API 及邮件收发日志。
4. **回退方式**：若遇异常，先停止容器，将 `docker-compose.yml` 切回旧镜像标签，并恢复升级前备份的 `data/main.db` 与配置后重启。

## 上游文档与许可

- 完整架构与高级配置请参阅上游文档：[Mailu 官方网站](https://mailu.io) · [Mailu 上游仓库](https://github.com/Mailu/Mailu)。
- 本项目沿用 [MIT 许可证](LICENSE.md)。公开提交与反馈问题前，请移除所有密钥、令牌与私人邮箱数据。
