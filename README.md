# fuvtt-plugins

FuVTT 插件的公开发布仓库：插件包（`plugins/*.fup`）放在 GitHub，玩家通过 Cloudflare 中转域名稳定下载，不再从车卡站或 NAS 拉取插件二进制。

- 中转站：<https://fuvtt.cardcat.dpdns.org>
- 同步清单：<https://fuvtt.cardcat.dpdns.org/plugins.json>
- 单插件直链：`https://fuvtt.cardcat.dpdns.org/<文件名>.fup`（例如 <https://fuvtt.cardcat.dpdns.org/cg-screen.fup>）
- 上游源码：`https://raw.githubusercontent.com/BlackCAT2403/fuvtt-plugins/main/...`（由 Worker `fuvtt-plugins-relay` 代理，仅放行 `plugins.json` 与 `plugins/<小写文件名>.fup`）

**给插件开发会话的放置规范与接入步骤见 [HANDOFF.md](HANDOFF.md)，请直接按它执行。**

## 目录结构

```
plugins.json               同步插件的远程清单（fus.plugin-sync.manifest.v1，由发布脚本维护）
plugins/<name>.fup         插件安装包（文件名小写、连字符、不含版本号；发布后不改名）
tools/publish.py           发布脚本：校验 .fup → 复制 → 更新清单 → GitHub API 提交 → 验证公网 sha256
README.md / HANDOFF.md     说明与规范
```

## 当前发布文件（初始迁移）

| 插件 | 文件 | 直链 |
| --- | --- | --- |
| cg_screen 0.5.50 | `plugins/cg-screen.fup` | <https://fuvtt.cardcat.dpdns.org/cg-screen.fup> |
| tempest_fuvtt 0.1.1 | `plugins/tempest-fuvtt.fup` | <https://fuvtt.cardcat.dpdns.org/tempest-fuvtt.fup> |

后续由「CG 插件」与「同步插件」两个独立插件替代/分工，各自按 `HANDOFF.md` 发布。`plugins/plugin-sync.fup` 与 `plugins.json` 中的同步插件条目由同步插件负责会话按规范首次发布（当前尚未发布，已为其预留文件名 `plugin-sync.fup`）。

## 发布一个新版本

```powershell
# 在本仓库目录（或任意一份 clone）里执行；Windows 可用 E:\TRPG\python313\python.exe
python tools/publish.py E:\FuVTT\fuvtt-forge\build\<mod>\<mod>.fup --file <name>.fup
```

脚本从 `.fup` 内的 `plugin.json` 读取 `id`/`version`，覆盖 `plugins/<name>.fup`，重写 `plugins.json` 的 `url`/`sha256`/`size`/`version`，把仓库文件通过 GitHub Git Data API 提交到 `main`（本机直连 github.com 的 `git push` 常被重置，脚本内置走 `api.github.com`，凭据取自本机 `git credential fill`），然后轮询公网直链直到字节哈希一致（中转边缘缓存最多约 60 秒）。完整约定见 [HANDOFF.md](HANDOFF.md)。

## 中转站（Worker）

- 工程：`E:\DND车卡站\06-其他项目\fuvtt-plugins-relay`（`fuvtt-plugins-relay`，自定义域 `fuvtt.cardcat.dpdns.org`）
- 只代理白名单路径：`/plugins.json`、`/<name>.fup`、`/plugins/<name>.fup`；其它路径 404，非 GET/HEAD/OPTIONS 405
- 响应带 `Access-Control-Allow-Origin: *`、`Cache-Control: public, max-age=60`、`ETag`；`/` 与 `/healthz` 返回服务信息
- 文件上限 64 MB；上游 404 → 404，其它上游错误/网络异常 → 502

## 注意

- 公开仓库：**不要**提交 token、Steam 信息、玩家存档、角色数据、车卡站源码或任何未发布素材；只提交 `.fup`、`plugins.json`、文档与发布脚本。
- 旧地址 `https://cardcat.dpdns.org/dnd/fuvtt/...` 在迁移期保留，但新版本默认值一律用新中转地址。
