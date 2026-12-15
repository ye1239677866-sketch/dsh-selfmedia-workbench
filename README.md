# 自媒体工作台

**DSH Self-Media Workbench** · DeepSeek Harness 桌面端插件

把公众号的**选题 → 写稿 → 审稿 → 排版 → 配图 → 发布**，和**绘图、爆文库、AI 新闻、热榜**放进同一个工作台。  
数据保存在你自己的电脑上，插件不内置任何模型密钥。

![自媒体工作台预览](assets/preview.png)

## 功能

- **公众号**：每日热榜、AI 新闻（AIHOT 时序流）、爆文库（公众号 / 小红书 / 10W+ / 贴图）、选题库、创作台、我的创作、发布管理、风格库、技能包。
- **绘图**：漫图创作、手绘风格库（含 12 个 CS 人像/二次元/纯视觉风格）、图型库、主色调、角色资产库、我的创作。
- **技能库**：查看随包分发的技能、它们挂在哪个工作台的哪个阶段。
- **设置**：Redfox Key、公众号 AppID/AppSecret、关联会话、生图模型/API、文本模型等，保存后立即生效。
- **图片预览**：风格、图型、爆文封面、角色资产都提供缩略图与详情预览；人像风格支持上传本人正面照片 / 头像（PNG / JPG / WebP，≤ 5 MB，可选美颜）。

### 界面预览

| 创作台 | AI 新闻（时序流） |
|---|---|
| ![创作台](assets/preview-compose.png) | ![AI 新闻](assets/preview-news.png) |

| 爆文库 | 绘图工作台 |
|---|---|
| ![爆文库](assets/preview-viral.png) | ![绘图](assets/preview-draw.png) |

## 安装

### 环境要求

| 项 | 要求 |
|---|---|
| 系统 | macOS / Windows / Linux |
| Python | 3.9 或更高（只使用标准库） |
| DSH | 已安装并至少启动过一次的 DeepSeek Harness 桌面端 |
| 磁盘 | 约 120 MB（含随包技能与风格图库） |

### 方式一：从 GitHub 安装（推荐）

```bash
git clone https://github.com/ye1239677866-sketch/dsh-selfmedia-workbench.git
cd dsh-selfmedia-workbench

# 1) 安装技能到 $DSH_HOME/skills / 初始化数据库 / 生成客户端
python3 install.py

# 2) 完全退出 DSH 后，把插件注册到 desktop profile
python3 install.py --mount

# 3) 重新启动 DSH
```

`python3 install.py --mount` 会：

1. 在 `~/.dsh/profiles/desktop/node_modules/` 下创建插件软链；
2. 在 profile 的 `package.json` 中写入 `dependencies` 与 `dsh.profile.bundles`；
3. 修改前保留 `package.json.bak`。

> Windows 上用 `py install.py` / `py install.py --mount`。  
> 如果 `DSH_HOME` 不在默认的 `~/.dsh`，先设置环境变量：`export DSH_HOME=/path/to/.dsh`。  
> macOS / Linux 上若没有 `python` 命令，请使用 `python3`。

### 方式二：下载 ZIP

从 GitHub **Releases** 下载 `dsh-selfmedia-workbench-0.3.0.zip`，解压后进入目录：

```bash
python3 install.py
python3 install.py --mount
```

然后完全退出并重启 DSH。

### 手动注册（可选）

如果不想用 `--mount`，可以先完全退出 DSH，再手动编辑 profile：

1. 将插件目录软链到 `~/.dsh/profiles/desktop/node_modules/dsh-selfmedia-workbench`；
2. 在 `~/.dsh/profiles/desktop/package.json` 的 `dependencies` 中加入：

   ```json
   "dsh-selfmedia-workbench": "link:/绝对路径/dsh-selfmedia-workbench"
   ```

3. 在 `dsh.profile.bundles` 中加入 `"dsh-selfmedia-workbench"`；
4. 启动 DSH，左侧栏会出现「自媒体工作台」。

> 运行中的 DSH 会占用 profile 目录，请先完全退出（含托盘）再执行安装 / 挂载。  
> 卸载插件不会删除你的 `workbench/` 数据；重新安装可继续使用。

## 首次使用

1. 打开左侧「自媒体工作台」；
2. 进入**设置**，按需填写 Redfox Key、公众号配置、生图 API 与模型（不填也能使用热榜/选题/技能库等基础功能）；
3. **爆文库**首次可点「采集爆文」；仓库自带一份 10W+ 公众号 / 贴图选题快照，打开即可浏览；
4. **AI 新闻**走 AIHOT 实时接口，需要联网；按发布时间倒序展示。

数据默认存放在插件目录下的 `workbench/workbench.db`（已加入 `.gitignore`，不会随仓库发布）。  
技能安装在 `$DSH_HOME/skills/`。

## 配置与隐私

- 本项目**不内置 API Key、Cookie 或账号密码**；密钥只保存你本机的 SQLite，设置页显示打码值。
- `workbench/`、`image-studio/`、`drafts/`、运行日志与本地截图不会进入 Git 仓库，也不会进入 Release 安装包。
- 爆文库/热榜/AI 新闻的数据来自第三方公开接口，请遵守各来源的使用条款。
- AIHOT 匿名接口的授权范围见 <https://aihot.news/terms>；对外商业发布前请自行确认授权。

## 目录结构

```text
dsh-selfmedia-workbench/
├── package.json           插件包信息与 DSH bundle 声明
├── cordis.patch.yml       插件挂载声明
├── install.py             一键安装 / 自动挂载 profile
├── lib/
│   ├── index.js           node 半：HTTP 路由、抓取代理、Python 调度
│   ├── client.template.js client 半源码
│   └── client.js          构建产物（由 gen-catalog.py 生成）
├── tools/                 建库、检查、抓数、生图、打包等命令行工具
├── skills/                随包分发的技能库（第三方，见 SKILLS-CREDITS.md）
├── assets/                README 预览图（已脱敏）
├── docs/                  方法与质量说明
├── locale/                插件详情页文案
├── media/                 插件图标
└── writing-dna/           写作风格分析方法论
```

修改界面请改 `lib/client.template.js`，然后运行：

```bash
python3 tools/gen-catalog.py
node --check lib/client.js
```

## 开发与打包

```bash
python3 tools/pack.py              # 生成 dist/dsh-selfmedia-workbench-0.3.0.zip
python3 tools/pack.py --dry-run    # 只查看打包清单
```

## 第三方技能与许可证

- **插件自身代码**采用 MIT 许可证，见 [LICENSE](LICENSE)。
- `skills/` 下为第三方技能，版权与许可证归各自作者所有，详见 [SKILLS-CREDITS.md](SKILLS-CREDITS.md) 与 [THIRD-PARTY-NOTICE.md](THIRD-PARTY-NOTICE.md)；MIT 不覆盖这些技能。
- 本项目仅做集成与编排，未修改第三方技能内部实现。
- 致谢：早期设计与部分实现来自 [wm-1688/dsh-workbench](https://github.com/wm-1688/dsh-workbench)，按其 MIT 许可继续维护与改造。

## 免责声明

- 素材抓取依赖第三方公开接口，接口变更或限流可能导致功能不可用。
- AI 生成的文稿与图片必须人工复核；使用作者对发布内容负责。
- 发布前请自行确认内容符合平台规范与法律法规。
