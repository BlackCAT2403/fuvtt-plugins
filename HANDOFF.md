# 插件接入规范（给插件开发会话）

本仓库 `BlackCAT2403/fuvtt-plugins` 是 FuVTT 插件的唯一公开发布点：插件包在 GitHub，玩家与插件更新器从 Cloudflare 中转 `https://fuvtt.cardcat.dpdns.org` 下载，不再从车卡站/NAS 拉取插件二进制。**CG 插件与同步插件作为两个独立插件分开打包、分开发布、各自占一个文件与一条清单。**

## 1. 放置位置与文件名

| 插件 | 仓库内文件 | 玩家安装/更新直链 |
| --- | --- | --- |
| CG 插件 | `plugins/cg-screen.fup` | `https://fuvtt.cardcat.dpdns.org/cg-screen.fup` |
| 同步插件 | `plugins/plugin-sync.fup` | `https://fuvtt.cardcat.dpdns.org/plugin-sync.fup` |

- 两个插件必须是两个独立的 `.fup`：各自的 `plugin.json`（独立 `id`、`version`、`modules`）、独立文件和 `plugins.json` 里的独立条目；**互不打包对方的代码/资源**。CG 的画面与展示逻辑不要放进同步插件，同步/更新逻辑也不要放进 CG 插件包。
- 文件名只用小写字母、数字、连字符、点号，以 `.fup` 结尾，**不带版本号**；第一次发布后不得改名（改名等于换直链）。若你的插件 `id` 不同，用 `<plugin_id 把下划线换成连字符>.fup`；当前为两个插件预留的名字就是上表的两个。
- 每次发布只覆盖自己的 `.fup`，不要动别人的文件，也不要手改 `plugins.json`（由脚本维护）。

## 2. 发布方法（每周任何时刻，先构建再发布）

```powershell
cd E:\DND车卡站\06-其他项目\fuvtt-plugins
# 让脚本自动按 plugin id 取文件名：
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\<mod>\<mod>.fup
# 或明确指定目标文件名：
E:\TRPG\python313\python.exe tools\publish.py E:\FuVTT\fuvtt-forge\build\<mod>\<mod>.fup --file plugin-sync.fup
```

脚本会：

1. 读取 `.fup`（zip）里的 `plugin.json`，校验 `id`（小写+下划线）、`version`、文件是否含 `plugin.json` 与 `content.pck`；
2. 复制到 `plugins/<name>.fup`，计算 `sha256` 与 `size`，重写 `plugins.json`（`generated_at` 用 UTC）；
3. 通过 GitHub Git Data API 把工作区受控文件提交到本仓库 `main`（`tools/publish.py` 内置；凭据来自本机 `git credential fill` 的 github.com 登录，不需要也不使用明文 token 文件）；
4. 轮询 `https://fuvtt.cardcat.dpdns.org/<name>.fup` 与 `plugins.json`，直到公网字节的 `sha256`/版本和清单一致（默认最多 150 秒，边缘缓存约 60 秒），不一致则退出码 2 提示稍后复查。

其它机器：`git clone https://github.com/BlackCAT2403/fuvtt-plugins.git` 后用同一条命令。**禁止**手动 force push，也不要直接 `git push`（这台电脑直连 github.com 会 `Connection was reset`，远端正本由脚本内的 GitHub API 提交维护）；在本仓库目录直接运行 `tools/publish.py` 即可。只提交 `plugins/<name>.fup`、`plugins.json`（以及经站长确认的文档/脚本改动）；严禁提交构建缓存、`.zip`、解包目录、任何 token/玩家数据/角色存档/车卡站源码。

## 3. 必须写进各自插件代码的默认地址

- **同步插件**默认远程清单：`https://fuvtt.cardcat.dpdns.org/plugins.json`（替换旧默认 `https://cardcat.dpdns.org/dnd/fuvtt/plugins.json` / `https://obr.dnd.center/fuvtt/plugins.json`）。
- **CG 插件**（及任何有自更新/安装链接提示的插件）自己的默认更新源与安装直链：`https://fuvtt.cardcat.dpdns.org/cg-screen.fup`。
- 规则：**单插件直链只用 `/<自己的文件名>.fup`**；`/plugins.json` 只给同步插件/清单读取方。不要再用 `cardcat.dpdns.org/dnd/fuvtt/...` 写死新版本。
- 迁移：旧地址与旧 `plugins.json` 在过渡期保留可用，但不再更新；已安装旧版（`registry.json` 的 `source_url` 指向旧地址）的玩家需要**用新直链重装一次**（或由主机同步/同步插件装上），之后才按新地址自动更新。同步插件清单切到新地址后，旧 `plugins.json` 中的条目也会逐步由新清单替换。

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
      "sha256": "<64位小写hex，整个.fup文件字节>",
      "enabled": true,
      "size": 155306
    }
  ]
}
```

- 一个插件只占一条；`id` 用 `plugin.json` 的真 id；`url` 必须是稳定直链 `https://fuvtt.cardcat.dpdns.org/<文件名>.fup`；`sha256`/`size` 必须与公网可下载到的字节一致；`enabled` 默认 `true`（脚本的 `--disabled` 可停用，但通常不用）。
- 更新一个版本 = 同一个 commit 里「覆盖 `.fup` + 更新该条目的 `version`/`sha256`/`size`」；不允许只改一个。旧版本不保留同名文件（稳定直链指向最新兼容版）；如果确需回滚，用发布脚本重新发布旧构建并递增/恢复版本号，并通知站长。
- 是否把同步插件自己列入清单由同步插件负责会话决定；列入时它也必须占独立文件并指向自己的直链，且要确认自更新流程不会锁住自己的文件。

## 5. FuVTT 包格式与兼容要求（按 2027-01-01 构建实测）

- `.fup` 是 zip，应含 `plugin.json`、`content.pck`、`SHA256SUMS.txt`；包体不超过 **64 MB**。
- `fus.plugin.v2`：局内联机模块，`host_api: 2`；`modules[]` 中 `network_version > 0` 且 `local_only: false` 的模块会进入主机联机清单，玩家加入时若本机没有/版本不符，会触发主机→玩家的插件同步（插件需提供可下载的归档与 `sha256`，主机在线时也可分块直传）。`network_version: 0` 或 `local_only: true` 的模块不进联机清单，不会被主机自动下发。
- `fus.desktop-module.v1`：仅本机桌面模块，只能手动安装或由同步插件从 `plugins.json` 下载，不能靠主机加入同步。
- 兼容的普通更新：递增插件 `version`（必要时同步递增 `modules[].version`）；只有协议不兼容才改 `network_version`（那会让旧版整机不兼容）。发布后用真实主机 + 玩家端各跑一次：主机开着插件建房、玩家首次加入能自动下载并进入，无「无法准备本战役要求的模块」提示。
- 玩家端看到的提示很泛化，真正失败原因在玩家端日志；调试时让玩家保留 `%APPDATA%\Godot\app_userdata\<游戏名>\logs\godot.log`，不要靠猜测改版本号。

## 6. 禁止事项

- 禁止把车卡站源码、`plugins.json` 以外的站点文件、玩家/角色/战役数据、Steam 信息、密钥/token 或未发布素材提交进本公开仓库。
- 禁止修改另一插件负责人的文件、提交历史、`tools/publish.py` 与本节规范（如规范确实需要改，先由站长确认）。
- 禁止用同一文件名发布两个不同插件，禁止把两个独立插件塞进同一个 `.fup`，禁止版本号不递增就覆盖同名文件。
