# fuvtt-plugins

FuVTT 插件的公开发布仓库：插件包放在 GitHub，通过 Cloudflare 中转域名稳定下载，不再从车卡站或 NAS 拉取插件二进制。

- 中转站：<https://fuvtt.cardcat.dpdns.org>
- 同步清单：<https://fuvtt.cardcat.dpdns.org/plugins.json>
- 单插件直链：`https://fuvtt.cardcat.dpdns.org/<文件名>`（例如 <https://fuvtt.cardcat.dpdns.org/cg-screen.fup>）
- 上游：`https://raw.githubusercontent.com/BlackCAT2403/fuvtt-plugins/main/...`（Worker `fuvtt-plugins-relay` 代理，仅放行 `plugins.json` 与 `plugins/<小写文件名>.fup|.zip`）

**给插件开发会话的放置规范与接入步骤见 [HANDOFF.md](HANDOFF.md)，请直接按它执行。**

## 目录结构

```
plugins.json               联机插件的同步清单（fus.plugin-sync.manifest.v1，由发布脚本维护）
plugins/<name>.fup         联机插件安装包（fus.plugin.v2 / fus.session-plugin.v1）
plugins/<name>.zip         桌面本地插件安装包（fus.desktop-module.v1）
tools/publish.py           发布脚本：校验包 → 复制 → 更新清单（仅联机插件）→ GitHub API 提交 → 验证公网 sha256
README.md / HANDOFF.md     说明与规范
```

## 当前发布文件

| 插件 | 类型 | 仓库文件 | 直链 |
| --- | --- | --- | --- |
| CG 弹窗（`cg_screen` 0.5.51） | 联机世界插件 `fus.plugin.v2` | `plugins/cg-screen.fup` | <https://fuvtt.cardcat.dpdns.org/cg-screen.fup> |
| 插件同步（`plugin_sync` 0.1.2） | 桌面本地模块 `fus.desktop-module.v1` | `plugins/plugin-sync.zip` | <https://fuvtt.cardcat.dpdns.org/plugin-sync.zip> |
| Tempest for FuVTT（`tempest_fuvtt` 0.1.1） | 联机世界插件 `fus.plugin.v2` | `plugins/tempest-fuvtt.fup` | <https://fuvtt.cardcat.dpdns.org/tempest-fuvtt.fup> |

### CG 弹窗与插件同步的分工

- **CG 弹窗**：联机世界插件。主持人在插件面板安装 `cg-screen.fup` 并启用后，玩家加入房间时由 FuVTT 自带的插件同步下载；用途是向全桌展示 CG 图片，并附带车卡站角色卡同步。
- **插件同步**：桌面本地模块，**不会出现在未安装它的电脑的插件列表里，也不会随房间自动下发**。每台想使用自动更新的电脑（主持人和玩家各自）都需要在 FuVTT 插件面板手动安装一次 `plugin-sync.zip` 并重启；安装后会出现在插件列表，后续按 `plugins.json` 自动检查并更新已安装的联机插件。
- `plugins.json` 只列联机插件；`plugin-sync.zip` 是桌面本地插件，故不写入清单（插件同步自身也会跳过桌面本地包，避免自我覆盖）。

## 发布一个新版本

```powershell
cd E:\DND车卡站\06-其他项目\fuvtt-plugins
# 联机插件（.fup）：写入/更新 plugins.json 对应条目
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\cg-screen\cg-screen.fup
# 桌面本地插件（.zip）：只托管文件，不写入 plugins.json
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\plugin-sync\plugin-sync.zip
```

脚本从安装包内的 `plugin.json` 读取 `id`/`version`/`schema`。联机插件会更新 `plugins.json` 的 `url`/`sha256`/`size`/`version`；桌面 `.zip` 只放入 `plugins/<name>.zip`，不改 `plugins.json`。提交通过 GitHub Git Data API 完成（本机直连 `github.com` 的 `git push` 常被重置，凭据由 `git credential fill` 取得），随后脚本轮询公网直链校验 sha256（默认最多 150 秒，Cloudflare 边缘缓存约 60 秒）。完整约定见 [HANDOFF.md](HANDOFF.md)。

## 中转站（Worker）

- 工程：`E:\DND车卡站\06-其他项目\fuvtt-plugins-relay`（Worker 名 `fuvtt-plugins-relay`，自定义域 `fuvtt.cardcat.dpdns.org`）
- 只代理白名单路径：`/plugins.json`、`/<name>.fup|.zip`、`/plugins/<name>.fup|.zip`；其它路径 404，非 GET/HEAD/OPTIONS 405
- 响应带 `Access-Control-Allow-Origin: *`、`Cache-Control: public, max-age=60`、`ETag`；`/` 与 `/healthz` 返回服务信息
- 文件上限 64 MB；上游 404 → 404，其它上游错误/网络异常 → 502

## 注意

- 公开仓库：**不要**提交 token、Steam 信息、玩家存档、角色数据、车卡站源码、未发布素材或测试包；只提交插件安装包、`plugins.json`、文档与发布脚本。
- 旧地址 `https://cardcat.dpdns.org/dnd/fuvtt/...` 与 `obr.dnd.center/fuvtt/...` 在过渡期保留，但新版本默认值一律用新中转地址。
