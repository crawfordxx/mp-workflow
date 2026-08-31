---
name: mp-workflow
description: 公众号创作总编排：账号定位、选题研究、长短文写作（强制 less-ai-tone 原生写作）、标题与正文配图（找图优先，GPT Image 2 兑底）、FIELD NOTE 黑红杂志风排版，以及直连微信 API 创建草稿。封面走内置的 Culture Fragment Poster Engine；需要动效时用 seedance 出视频转 GIF。只创建草稿，绝不自动发表。触发：用户要写、改、排版、发布或研究微信公众号文章，做账号定位、标题优化、选题/爆款分析、正文配图或创建草稿时。
---

# 微信公众号创作工作流（自包含发布链路 · 排版风格锁定）

这是一个**按需路由**的公众号创作工作流，不是每次都从选题跑到发布：用户只要排版就只排版，只要标题就只做标题，只要定位就只做定位。正文始终使用本目录的 `render.py` 渲染，发布始终使用本目录的 `publish.py` 创建草稿。

先把本 `SKILL.md` 的目录解析为绝对路径，以下记为 `SKILL_DIR`。调用脚本或读取 `DESIGN.md`、`references/` 时始终用 `SKILL_DIR`，不要假设当前目录正确。

账号凭据只走环境变量，绝不写进文章、日志、skill 或仓库：

| 环境变量 | 含义 | 获取位置 |
|---|---|---|
| `WECHAT_APPID` | 公众号 AppID | mp.weixin.qq.com → 设置与开发 → 基本配置 |
| `WECHAT_SECRET` | 公众号 AppSecret | 同上 |
| `LUMINA_API_KEY` | GPT Image 2 生图密钥（可选，需生成图/封面时） | 在 [luminaapis.com](https://luminaapis.com) 申请 |

## 路由

| 用户目标 | 执行内容 | 必读参考 |
|---|---|---|
| 定位、简介、欢迎语、菜单 | 定位诊断与三件套，不写文章 | [定位](references/positioning.md) |
| 找选题、研究爆款、每日 AI 选题 | 候选、证据、对标、选题 | [爆款拆解](references/viral-benchmark.md) |
| 写长文、改稿、素材整合 | 写作诊断、提纲、成稿、质检 | [写作质检](references/writing-quality.md) |
| 1000 字内短文 | 单点短文与质检 | [写作质检](references/writing-quality.md) |
| 起标题、标题改写、A/B | 内容简报、标题矩阵、风险评分 | [标题系统](references/title-system.md) |
| 正文配图 / 视频 | 找图优先、GPT Image 2 兜底、视频转 GIF | [视觉输出](references/visual-quality.md) + `DESIGN.md` |
| 排版、预览、推草稿 | 渲染、上传图片、校验草稿、创建草稿 | 本文件 + `DESIGN.md` |

## 推荐全链路

```text
定位（按需） → 找候选 → 证据与对标 → 选题 → 内容简报 → 标题矩阵
  → 原生写 markdown（强制 less-ai-tone）→ less-ai-tone 白名单清理
  → 找图优先配图（无合适图用 GPT Image 2）→ Culture Fragment 封面
  → 需要动效时 seedance 出视频 → 转 GIF 进文章 → 加微信二维码广告
  → upload_img / upload_thumb → render.py → validate_draft → create_draft → 后台人工发表
```

每次全链路任务在文章目录保留：

```text
article/
├── selection-analysis.md       # 仅研究选题时需要
├── wechat-benchmark.md         # 仅研究选题时需要
├── sources.json                # 来源、日期、许可与数据边界
├── title-matrix.md             # 标题候选、评分、风险
├── article.md
├── quality-check.md
├── img/
│   ├── 01-主题.png
│   └── cover.png
│   └── 微信二维码.png
├── images.json
├── content.html
├── preview.html
└── draft.json
```

## 1. 账号定位模式

仅在用户明确问定位、简介、关注后回复、菜单或新号起步时使用。先读已有文章或草稿；没有材料才做分层访谈。先让用户确认一句话定位，再交付简介、自动回复和菜单。所有字数必须在输出前校验，缺少的链接、资料、社群或经历必须列入待补清单，不能编造。完整规则见 [定位](references/positioning.md)。

## 2. 研究选题模式

### 来源与证据边界

默认直接搜索 X、公开可访问的公众号文章、产品官方公告、文档、代码仓库或论文；不能绕过登录、访问控制或反爬限制。X 用于发现讨论信号，公众号样本用于中文读者、标题与呈现方式的对标，两者不能互相替代。

`baokuan-article-analysis`、`gzh-explosive-content-detector`、`global-content-search`、`xhs-hotnotes` 等外部 skill 或数据源**不是本 skill 的内置依赖**。只有用户已经安装、配置并允许使用时才能调用；不得安装、复制其第三方接口脚本、索取或保存密钥。数据源不可用时回退公开搜索，并诚实标注数据缺口。

### 选题步骤

1. 收集 3–5 个候选，记录 URL、作者、发布时间、可见互动数据和数据缺口。AI 新闻优先最近 24 小时，教程可放宽至 7 天。
2. 按 [爆款拆解](references/viral-benchmark.md) 分析标题钩子、首屏、结构、证据、实用价值、传播动机、时机与风险，写入 `selection-analysis.md`。
3. 对标至少 3 篇同主题或同受众的公众号文章，记录可迁移的标题机制、首屏、长度、章节、案例、配图和结尾动作，写入 `wechat-benchmark.md`。
4. 有阅读、转发、评论时，优先与同账号近期 10–20 篇的基线比较；没有可信基线只能写「吸引力分析」或「讨论价值」，不能断言「爆款」。
5. 新闻必须用一手来源核验事件与日期。文章中明确区分事实、引用观点和自己的分析。
6. 保存 `sources.json`：来源 URL、访问日期、主张、证据类型、许可/署名条件、是否已核验。图片许可不清时不复用。
7. 信息不足、来源无法核验、样本不足或访问失败时，保留已完成的分析与来源清单，说明阻塞点，不用猜测补齐。

## 3. 写作与标题

写文章前，按 [写作质检](references/writing-quality.md) 判断用户手上是想法、素材、提纲、半稿或成稿，选择相应写法。长文默认 1500–4000 字；短文默认 1000 字内、纯文字、不配图。用户明确要求纯文字群发时才压到 300 字内并去标题。

**原生写作（强制）：写稿与改稿必须走 [less-ai-tone](references/less-ai-tone.md)。** 下笔前先读它，按其白名单规则约束行文；成稿后再按它做一遍清理。清理只动规则命中的 AI 痕迹，不改文章框架、不增删观点与事实，未命中规则的句子逐字保留。

- 开头第一段必须独立有信息量；长文单段约 ≤90 字，短文约 ≤70 字。
- 教程、观点和趋势文必须写清边界或代价；结尾只给一个具体动作。
- 不编造案例、数据、引用、人名、体验或作者立场；未提供的内容写进待补清单。
- 输出文章时保存 `quality-check.md`，包含字数、最长段、首段、边界段、事实来源、CTA 检查结果，以及 less-ai-tone 清理的命中与改写记录。

### 文末微信广告（长文默认）

长文在参考资料之后固定追加一个联系区，作为全文唯一的行动引导：

```markdown
## 深度学习 AI，找我

想系统地把 AI 用进工作、产品、设计或内容创作，可以加我微信聊聊。

![微信二维码](img/微信二维码.png)

> 扫码添加微信，备注「AI 学习」，免费领取 AI 学习资料。
```

- 二维码必须是用户提供、可正常识别的图片，保存为 `img/微信二维码.png`，上传后写入 `images.json` 并重新渲染。
- 用户没有提供二维码时，不能生成或伪造二维码；明确提示需要补充二维码后再创建草稿。
- 用户明确要求不带广告、短文或纯文字群发时，不追加该联系区。

标题先读 [标题系统](references/title-system.md)。完整文章默认生成 10–12 个、至少覆盖 6 类标题机制；用户只需标题时可给 5 个。每个标题都标明机制、评分和风险，标题承诺必须由正文兑现。高风险标题不得作为综合首选。

## 4. 正文配图（找图优先，GPT Image 2 兑底；视频转 GIF）

1. **先按段落主题网上找图**：为需要视觉的段落提炼「主体 + 场景 + 情绪」检索词，找真实、有证据感的图（现场图、实物图、截图）。注意版权与来源，存疑不用；找不到合适的不硬凑。
2. **找不到合适的才生成**：用 GPT Image 2。API 在 [luminaapis.com](https://luminaapis.com) 申请，密钥放 `LUMINA_API_KEY`（调用方式见 `$ai-my-zhongzhuan`）；提示词按 [视觉输出](references/visual-quality.md) 写清读者、主体、构图、配色与禁止项，图片文字只留标题与 3–6 个短节点。
3. 一张图只讲一句话，讲不完就拆图；不得把文章整段、密集表格或未核验数据塞进图片。
4. 生成后必须真看：主题是否一眼可懂、文字是否正确、有无无关 logo/水印、缩小后是否可读。问题只针对一个明确点迭代，再验图。
5. 将选定图片移入文章目录 `img/01-主题.png` 等路径。Markdown 使用 `![图注](img/01-主题.png)`；后续 `upload_img` 并写入 `images.json`。
6. **需要动态视觉时**：按集成的 [seedance-prompt-skill](references/seedance-prompt-skill/SKILL.md) 写 Seedance 2.0 提示词生成视频，再转 GIF 进文章（微信正文不支持 `<video>`）：

   ```bash
   ffmpeg -i in.mp4 -r 12 -vf "scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif
   ```

   GIF 时长 ≤8 秒、体积 ≤5MB，按配图规则插入 `![图注](img/xx.gif)`。无合适的动态需求就不做视频。

## 5. 渲染与本地预览

完整视觉约束在同目录 `DESIGN.md`，排版风格已锁定，不提供多风格切换。

```bash
python3 "$SKILL_DIR/render.py" article.md --images images.json -o content.html
python3 "$SKILL_DIR/render.py" article.md -o content.html --preview preview.html --title "标题"
```

- `images.json` 形如 `{ "img/01.png": "<上传后的 mmbiz URL>" }`。预览时可不传，使用本地图路径。
- `preview.html` 是手机宽度预览，提供「复制 HTML」按钮；复制的仅是文章内联 HTML，不含预览工具栏和脚本。
- 产物使用微信可粘贴的内联 HTML；字体名在 `style="..."` 内必须使用单引号，不能改成双引号。

### 支持的 Markdown

| 写法 | 渲染结果 |
|---|---|
| frontmatter | `issue` 期号 / `column` 栏目眉头 / `eyebrow` 红眉题 / `tag` 网点条小字 / `footer_left` `footer_right` |
| `# 大标题` | 文中大标题；`//` 强制断行；`==…==` 部分变红 |
| `## 小节` | 自动编号 `01 02 03…` 红色等宽 + 黑粗标题 + 上方细线 |
| `> 引用` | 红左边线引用框，连续多行合并 |
| `>> 金句` | 红底白字卡：第一行大字，其余行小字副句 |
| `!! 宣言` | 超大粗体收尾金句，连续行各自成行 |
| `![图注](img/01.png)` | 自动图号「图 N」；连续两张自动并排双列（需同宽高比） |
| `**词**` / `==短语==` | 墨黑粗体 / 红字浅粉底高亮 |
| `^^短语^^` | 红底白字胶囊，留给最重的口语强调 |
| `` `English` `` | 等宽灰底胶囊（GitHub、know how 这类英文词） |
| `[文字](https://...)` | 安全的微信蓝可点击链接 |

页脚自动渲染黑条红条与「N IMGS / CANVAS · SIGNAL RED」，N 为正文图片数。`--issue / --column / --eyebrow / --tag / --footer-left / --footer-right` 可覆盖 frontmatter。完整风格规范见 `DESIGN.md`；完整示例见 `examples/demo.md`。

## 6. 封面（Culture Fragment 规范，已内置）

封面审美强制走本仓库集成的 [culture-fragment-poster-engine](references/culture-fragment-poster-engine/SKILL.md)。生成前先读它：把主题转成现代、克制、高级的编辑海报语言，提炼 2–4 个视觉基因，只出一条最强方向，不堆多方案。生成工具默认 GPT Image 2（`LUMINA_API_KEY`，见 luminaapis.com），无 API 时回退 `$imagegen` 内置模式。

封面必须是原生图文封面：将文章 `# 标题` 的完整文字直接放进生成提示词，要求 imagegen 准确渲染。不能只靠微信后台标题，也不能用正文配图、无文字封面或 HTML/SVG 代替。图中文字必须只有文章标题；图片文字有误时，针对文字准确性重新生成并复检。

固定要求：

1. 画幅为 2.35:1 横图；核心标题和主体必须落在正中央 42.6% 宽度安全区，兼顾完整横图、中央 1:1 裁切和消息列表缩略图。
2. 图像方向默认选「编辑型拼贴」或「标本/研究系统海报」：界面碎片、模块化图窗、细测量线、纸张或旧印刷颗粒、留白和一处小面积朱红强调。根据文章主题替换主体，不复制任何现成海报。
3. 标题是画面主要资产。使用大字号、高对比中文宋体感或出版物标题字体；采用非对称构图、裁切、图像窗口或信息墙中的至少一种结构动作。禁止普通居中标题堆叠。
4. 色彩限制为一主色、一辅色和一处强调色；默认米白、炭黑、暖灰和信号红 `#D5001C`。禁止霓虹、渐变轰炸、3D 玻璃、素材库人物、旅游纪念品感、无关 logo 和水印。
5. imagegen 提示词保持紧凑，包含画幅、主题、视觉基因、构图、标题原文、色彩、材质和禁用项；不要把完整文章或复杂表格塞进提示词。

将验收后的成图保存为文章目录 `img/cover.png`（已有文件则新建版本号），并上传为永久素材封面。只生成一张最终封面，不做九宫格或多风格拼接。人工检查中文标题、完整横图、中央裁切和缩略图；任一视图不通就重做。详情见 [视觉输出](references/visual-quality.md)。

## 7. 上传、校验与建草稿

```bash
export WECHAT_APPID=<公众号 AppID>
export WECHAT_SECRET=<公众号 AppSecret>

python3 "$SKILL_DIR/publish.py" myip
python3 "$SKILL_DIR/publish.py" token
python3 "$SKILL_DIR/publish.py" upload_thumb ./img/cover.png
python3 "$SKILL_DIR/publish.py" upload_img ./img/01-主题.png
python3 "$SKILL_DIR/publish.py" upload_img ./img/微信二维码.png
python3 "$SKILL_DIR/render.py" article.md --images images.json -o content.html
python3 "$SKILL_DIR/publish.py" validate_draft draft.json
python3 "$SKILL_DIR/publish.py" create_draft draft.json
```

`upload_thumb` 返回永久素材 `media_id`，用于封面；`upload_img` 返回正文 mmbiz URL，填入 `images.json`。所有正文图上传完成后，必须重新渲染 `content.html`。

`draft.json`：

```json
{"articles":[{
  "title":"不超过 32 字符",
  "author":"署名",
  "digest":"不超过 128 字符，可空",
  "content":"content.html 的内联 HTML",
  "content_source_url":"原文链接，可空",
  "thumb_media_id":"upload_thumb 返回的 media_id",
  "show_cover_pic":1
}]}
```

先运行 `validate_draft`，它不会请求微信 API，会检查必填字段、标题、摘要、正文长度、封面 ID 和封面开关。`create_draft` 也会重复校验后才请求 API。它**只会创建草稿**；最终必须到 mp.weixin.qq.com 草稿箱人工点「发表」。

### IP 白名单

发布机器的出口公网 IP 必须在公众号后台白名单中，否则微信会回 `40164`。唯一权威来源是同一台机器运行 `publish.py myip` 后微信回显的 IP；不要用第三方查 IP 网站代替。后台路径：设置与开发 → 基本配置 → IP 白名单。添加白名单需要管理员手动确认，无法 API 自动化；家庭动态 IP 变化后须重加。

## 排错

| 现象 | 处理 |
|---|---|
| `40164 invalid ip` | 运行 `publish.py myip`，把微信回显 IP 加入白名单 |
| `41002 appid missing` | 设置 `WECHAT_APPID` |
| `40001 invalid credential` | 核对或重置 `WECHAT_SECRET` |
| `45002 content too long` | 压缩 HTML 或拆分文章 |
| `validate_draft` 失败 | 先修复报出的字段，再执行上传或建草稿 |
| 正文图不显示 | 确认先 `upload_img`、写入 `images.json`，再重新渲染 |
| 封面分享被裁坏 | 让核心标题/主体回到中间 42.6% 安全区后重新生成 |
| imagegen 图片有错字或无关元素 | 基于已验图结果只描述一个定向修改，再生成并复检 |
| 缺 `requests` | `pip3 install requests` |
| GIF 太大或不动 | 压到 ≤8s / ≤5MB；确认走 `upload_img`（GIF 也是图片素材） |
| 生图 401/无配额 | 检查 `LUMINA_API_KEY`；去 luminaapis.com 确认余额与模型权限 |
