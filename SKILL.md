---
name: mp-workflow
description: 给微信公众号写文章并一键发到草稿箱的自包含 skill。把 markdown 渲染成「技术 markdown 风」微信 HTML（中文序号标题 + 行内代码胶囊 + One Dark 代码块 + 浅色引用块），再用内置 publish.py 直连微信 API 建草稿。账号走 WECHAT_APPID / WECHAT_SECRET 环境变量配置，不绑定特定公众号，不依赖外部引擎。触发：用户要给微信公众号写文、发文、推草稿、排版文章时。
---

# 微信公众号文章工作流（自包含 · 排版风格已锁定）

把 markdown 文章排成微信公众号能直接粘贴的 HTML，再直连微信 API 推到草稿箱。

这个 skill **自包含**：排版（render.py）、发布（publish.py 直连微信 API）全在本目录跑，不依赖任何外部 CLI 或在线服务。它固化了一套**技术 markdown 风**排版和一条**发布链路**——默认就用这套，不用每次重做设计。

账号信息全部走环境变量，仓库里**不存任何凭据**：

| 环境变量 | 含义 | 哪里拿 |
|---|---|---|
| `WECHAT_APPID` | 公众号 AppID | mp.weixin.qq.com → 设置与开发 → 基本配置 |
| `WECHAT_SECRET` | 公众号 AppSecret（开发者密码） | 同上页面 |

## 全流程

```
写 markdown → (可选)去 AI 味 → render.py 渲染成微信 HTML
           → (可选)做封面 → publish.py 传图 → 拼 draft.json → publish.py create_draft → 回后台手动发表
```

### 1. 写正文

- 用 markdown 写正文，约定见下方表格。
- **可选去 AI 味**：文风对「AI 味」敏感的话，先用任意去 AI 味/润色工具过一遍（白描、不堆金句和排比三连、少用破折号、不写假坦诚开场、不拔高）。这一步与排版无关，是否做看你。

### 2. 渲染（风格已锁定，别重做设计）

```bash
python3 render.py <article.md> --images <images.json> -o content.html
# 本地预览（手机宽度，本地图渲染）：
python3 render.py <article.md> -o /tmp/c.html --preview preview.html --title "<标题>"
# 起本地 http server 看 preview.html（file:// 会被浏览器拦）；mmbiz 图站外是防盗链占位符，属正常
```

- `images.json`：`{ "img/01.png": "<上传后的 mmbiz url>", ... }`，把 markdown 本地图路径映射成微信图 URL。预览可不传（默认用本地路径）。
- 可选 `--brand` / `--tagline` / `--site` 给文末加一张品牌卡；都不传就没有文末卡。
- 产物是**微信可直接粘贴的内联 HTML**：纯 `<section>` + 行内 style，font-family 字体名用单引号（绝不能在 `style="..."` 里嵌双引号，否则提前闭合 style 导致样式失效——踩过的坑）。

### 3. 封面（可选）

封面**可选**。用任意图像生成工具或现成图做一张 2.35:1 的头图即可，再 `upload_thumb` 当封面。视觉建议见 DESIGN.md §5。没有封面也能建草稿，回后台再补。

### 4. 传图 + 建草稿（内置 publish.py，直连微信 API）

```bash
export WECHAT_APPID=<你的公众号 AppID>
export WECHAT_SECRET=<你的公众号 AppSecret>     # 不入库
python3 publish.py myip                         # 先看出口 IP 是否在白名单（见下「IP 白名单」）
python3 publish.py token                        # 体检：能拿到 access_token 说明这台机器能发

python3 publish.py upload_thumb ./img/cover.png # 封面 → 打印永久素材 media_id（作 thumb_media_id）
python3 publish.py upload_img   ./img/01.png    # 正文图 → 打印 mmbiz url（填进 images.json）
# 带 images.json 重渲染 content.html，再拼 draft.json（见下），然后：
python3 publish.py create_draft draft.json      # 打印草稿 media_id，进后台待人工发表
```

`draft.json` 结构（title ≤32 字，digest 压到 80-100 字）：

```json
{"articles":[{
  "title":"≤32字",
  "author":"<署名>",
  "digest":"80-100字",
  "content":"<content.html 的内联 HTML>",
  "content_source_url":"<原文链接，可空>",
  "thumb_media_id":"<upload_thumb 返回的 media_id>",
  "show_cover_pic":1
}]}
```

- API 只能推**草稿**，最终群发要回 mp.weixin.qq.com 后台手动点「发表」（平台限制，与工具无关）。
- `digest` 官方文档说上限 128 字，但实测中文摘要超过 ~120 字就会被 `45004` 拒掉（微信按自己的口径算长度）。写 80-100 字最稳。

#### IP 白名单（最常踩的坑）

公众号开发接口默认开 IP 白名单：调微信 API 的机器，其**出口公网 IP 必须在白名单里**，否则 `40164`。

- **要加哪个 IP？认准一条：谁来跑发布，就用谁的出口 IP。** 别用 ipify/cip.cc 等查询服务——它们查到的不一定是微信看到的那个出口（沙箱/代理环境尤其会偏）。唯一权威来源是**问微信**：在那台机器上跑 `python3 publish.py myip`，它直接拿微信回显的 IP，告诉你「该加哪个」或「已在白名单」。
- **Mac / Windows 跑法一样**（纯 Python）：Mac `python3 publish.py myip`；Windows `py publish.py myip` 或 `python publish.py myip`。各自跑、各自把结果里的 IP 加进白名单。
- 同一路由器下的多台机共用一个出口 IP，只需加一个；不同网络才需要分别加。
- **加白名单本身只能手动**：mp.weixin.qq.com → 设置与开发 → 基本配置 → IP白名单，保存时要管理员扫码确认，微信**没有改白名单的 API**，自动化不了这一步。
- 家庭动态 IP 会变，变了就 `40164`、重跑 `myip` 重加。要真正「一劳永逸自动发」，就从**固定 IP 的机器**发（如一台云服务器）。

## markdown 约定（render.py 识别）

| 写法 | 渲染成 |
|---|---|
| `# 标题` | 文章标题（正文不重复；后台单独填或 --title） |
| `## 小节` | 中文序号标题（一、二、三…）+ 底部细线 |
| `### 项目` | 数字序号(01/02)粗体扁平小标题（无卡片） |
| `> 金句` | 浅灰底 + 左灰条引用块 |
| `- 列表项` | 朱红圆点列表 |
| ` ``` …``` ` | One Dark 深色代码块（顶部黄字标签） |
| `![alt](path)` | 细边框配图 + 居中图注 |
| `---` | 细分隔线 |
| 行内 `**词**` | 粗体墨黑（冷静，不上色） |
| 行内 `（English）` | 行内代码胶囊（浅灰底 + 朱红等宽字）← 项目英文名 / 命令名走这个 |
| 行内 `==短语==` | 朱红粗体（唯一暖强调，克制） |
| 行内 `[文字](url)` | 微信蓝链接 |

## 风格速记（完整见同目录 DESIGN.md）

克制 / 技术 / 冷静。正文 #2B2B2B、行距 1.8、字距 .02em。单一暖强调用品牌朱红深色 #C0431F（白底/浅灰底均 ≥4.5:1），链接用微信蓝 #576B95，代码块用 One Dark #282C34。**红色当文字时一律用 #C0431F 不用亮朱红 #E8552D**（后者当文字只有 3.6:1，太浅）。无 emoji、无渐变、无花哨色块。插画只用在封面/配图，不管正文字体。

## 排错

| 报错 | 原因 | 修复 |
|---|---|---|
| `40164 invalid ip ...` | 出口 IP 不在白名单 | 把回显的 IP 加进后台白名单；动态 IP 换了要重加 |
| `41002 appid missing` | 没设 AppID | `export WECHAT_APPID=<你的公众号 AppID>` |
| `40001 invalid credential` | AppSecret 错/被重置 | 核对 `echo $WECHAT_SECRET` 与后台一致 |
| `45002 content too long` | 草稿正文 > 20000 字符 | 精简 HTML 或拆多篇 |
| `45004 description out of limit` | digest 太长（中文 ~120 字就超） | 摘要压到 80-100 字 |
| 正文图不显示 | 用了外链而非微信图 | 先 `upload_img`，用返回的 mmbiz url |
| `缺 requests` | 环境没装 | `pip3 install requests` |
