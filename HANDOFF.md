# 插件接入规范（给插件开发会话）

本仓库 `BlackCAT2403/fuvtt-plugins` 是 FuVTT 插件的唯一公开发布点：插件包在 GitHub，玩家与插件更新器从 Cloudflare 中转 `https://fuvtt.cardcat.dpdns.org` 下载，不再从车卡站/NAS 拉取插件二进制。**CG 插件与同步插件作为两个独立插件分开打包、分开发布、各自占一个文件。**

## 1. 放置位置与文件名

| 插件 | 仓库内文件 | 安装直链 | 类型 |
| --- | --- | --- | --- |
| CG 弹窗 | `plugins/cg-screen.fup` | `https://fuvtt.cardcat.dpdns.org/cg-screen.fup` | 联机世界插件 `fus.plugin.v2` |
| 插件同步 | `plugins/plugin-sync.zip` | `https://fuvtt.cardcat.dpdns.org/plugin-sync.zip` | 桌面本地模块 `fus.desktop-module.v1` |

- 两个插件必须独立打包：各自的 `plugin.json`（独立 `id`、`version`、`modules`）、独立文件和各自直链；**互不打包对方的代码/资源**。CG 的画面与展示逻辑不要放进同步插件，同步/更新逻辑也不要放进 CG 插件包。
- 文件名只用小写字母、数字、连字符、点号，**不带版本号**；首次发布后不得改名。
- 联动打包的扩展名规则：`fus.plugin.v2`（联机世界插件）→ `.fup`；`fus.desktop-module.v1`（桌面本地模块）→ `.zip`。脚本会按 `plugin.json` 的 schema 自动处理，不需要手改。
- 每次发布只覆盖自己的文件；`plugins.json` 由发布脚本维护，不要手改。

## 2. 发布方法

```powershell
cd E:\DND车卡站\06-其他项目\fuvtt-plugins
# 联机插件（.fup）：更新 plugins.json 对应条目
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\cg-screen\cg-screen.fup
# 桌面本地插件（.zip）：只托管文件，不写入 plugins.json
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\plugin-sync\plugin-sync.zip
```

脚本会：

1. 读取安装包（zip）里的 `plugin.json`，校验 `id`（小写+下划线）、`version`、schema；`fus.plugin.v2` 必须有 `content.pck`，桌面模块不要求；
2. 复制到 `plugins/<pid 下划线换连字符>.<fup|zip>`，计算 `sha256` 与 `size`；联机插件同时写入 `plugins.json` 的对应条目（`id`/`version`/`url`/`sha256`/`size`/`enabled`），桌面 `.zip` 不改清单；
3. 通过 GitHub Git Data API 把 `git ls-files` 列出的文件内容提交到 `main`（凭据来自本机 `git credential fill` 的 github.com 登录，无需也禁止提交明文 token）；**新增的安装包/脚本要先在工作区 `git add` 才会被包含**；
4. 轮询 `https://fuvtt.cardcat.dpdns.org/<name>`，联机插件还核对 `plugins.json` 的版本与 sha，直到公网字节一致（默认最多 150 秒，Cloudflare 缓存约 60 秒）；不一致退出码 2，可稍后重跑。

**禁止**手动 force push，也不要直接用 `git push`（本机直连 github.com 常被重置；远端由脚本内的 GitHub API 提交维护）。只提交插件安装包、`plugins.json` 与文档脚本；严禁提交构建缓存、解包目录、token/玩家数据/角色存档/车卡站源码。

## 3. 必须写进插件代码的默认地址

- **插件同步**默认远程清单：`https://fuvtt.cardcat.dpdns.org/plugins.json`（替换旧默认 `https://cardcat.dpdns.org/dnd/fuvtt/plugins.json` / `https://obr.dnd.center/fuvtt/plugins.json`）。
- **CG 弹窗**的更新源/安装直链：`https://fuvtt.cardcat.dpdns.org/cg-screen.fup`。
- 规则：**单插件直链只用 `/<自己的文件名>`**；`/plugins.json` 只给同步插件/清单读取方。新版本不要再用 `cardcat.dpdns.org/dnd/fuvtt/...` 或 `obr.dnd.center/...`。
- 迁移：旧地址与旧清单在过渡期保留但不再更新；已安装旧版（`registry.json` 的 `source_url` 指向旧地址）的电脑需用新直链重装一次（或由插件同步装上），之后才按新地址自动更新。

## 4. `plugins.json` 契约（不要改 schema）

```json
{
  "schema": "fus.plugin-sync.manifest.v1",
  "generated_at": "2027-01-02T00:00:00Z",
  "plugins": [
    {
      "id": "cg_screen",
      "version": "0.5.51",
      "url": "https://fuvtt.cardcat.dpdns.org/cg-screen.fup",
      "sha256": "<64位小写hex，整个 .fup 文件字节>",
      "enabled": true,
      "size": 153765
    }
  ]
}
```

- 一个联机插件只占一条；`id` 用 `plugin.json` 的真 id；`url` 为稳定直链 `https://fuvtt.cardcat.dpdns.org/<文件名>`；`sha256`/`size` 与公网可下载字节一致；`enabled` 默认 `true`。
- **桌面本地插件（`fus.desktop-module.v1` 的 `.zip`）不写入 `plugins.json`**：「插件同步」会拒绝 `fus.desktop-module.v1` 包，避免用它自动覆盖本地桌面模块。插件同步自身由各台电脑首次手动安装一次。
- 更新版本 = 同一个 commit 里覆盖安装包并更新清单里该条目的 `version`/`sha256`/`size`；不允许只改一个，也不允许同版本换内容（FuVTT 会以 `plugin_version_conflict` 拒绝；每次内容变化必须递增 `version`）。
- 若把同步插件自己列入清单，必须先确认其包格式与自更新流程不会互相锁死；当前为桌面模块，不列入。

## 5. FuVTT 包格式与兼容要求（按 2027-01-01 构建实测）

- `.fup` 是 zip，应含 `plugin.json`、`content.pck`、`SHA256SUMS.txt`；包体不超过 **64 MB**。桌面模块 `.zip` 含 `plugin.json` 与被嵌入的 SDK/脚本，无 `content.pck`，同样不超过 64 MB。
- `fus.plugin.v2`：局内联机模块，`host_api: 2`；`modules[]` 中 `network_version > 0` 且 `local_only: false` 的模块进入主机联机清单，玩家加入时若本机没有/版本不符，会触发主机→玩家的插件同步（插件需提供可下载归档与 `sha256`，主机在线时也可分块直传）。
- `fus.desktop-module.v1`：仅本机桌面模块（`local_only: true`），不能靠主机加入同步，也不会自动出现在别人的插件列表里；每台电脑需在 FuVTT 插件面板粘贴其 `.zip` 直链安装一次并重启。安装成功后它才会出现在该机插件列表。
- 兼容的普通更新：递增插件 `version`（必要时同步递增 `modules[].version`）；只有协议不兼容才改 `network_version`。发布后用真实主机 + 玩家端各跑一次：主机开插件建房、玩家首次加入能自动下载并进入，无「无法准备本战役要求的模块」提示。
- 玩家端提示通常很泛化，真正失败原因在玩家端日志：让玩家保留 `%APPDATA%\Godot\app_userdata\<游戏名>\logs\godot.log`，不要靠猜改版本号。

## 6. 禁止事项

- 禁止把车卡站源码、玩家/角色/战役数据、Steam 信息、密钥/token、测试包或未发布素材提交进本公开仓库。
- 禁止修改另一插件负责人的文件、提交历史、`tools/publish.py` 与本节规范（规范如需调整，先由站长确认）。
- 禁止用同一文件名发布两个不同插件，禁止把两个独立插件塞进同一个安装包，禁止版本号不递增就覆盖同名文件。
