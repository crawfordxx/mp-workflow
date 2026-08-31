# 公众号 · 锁定排版风格（FIELD NOTE 黑×红杂志风）+ 视觉管线

一套杂志「田野笔记」气质的微信公众号排版，配一条找图优先的视觉管线。**唯一风格，不提供切换。** 由 `render.py` 实现，输出微信可直接粘贴的纯内联 `<section>` HTML。

## 1. 气质

像一本设计好的实地观察手帐：冷静的黑白灰 + 唯一的信号红，等宽英文做「仪器标注」，中文黑体做正文。无 emoji、无渐变彩块、无圆角卡片堆叠。

## 2. 色板（角色分明）

| 角色 | 值 | 用途 |
|---|---|---|
| 信号红 | `#D5001C` | 序号、眉题、标题红字、引用左线、金句卡底、图号、`==强调==`（白底 ≈5.4:1） |
| 墨黑 | `#1A1A1A` | 标题、`**粗体**` |
| 正文 | `#2E2E2E` | 长文正文 |
| 弱文字 | `#9A9A9A` | 页脚、网点条右侧小字、图注 |
| 细线 | `#E8E8E8` | 章节分隔线 |
| 黑条 | `#111111` | 页头页脚横带、眉头下划线 |
| 浅粉底 | `#FBE9EA` | `==红==` 高亮底 |
| 图片框 | `#D8D8D8` | 图片 1px 细边 |
| 链接 | `#576B95` | 微信默认链接蓝 |

⚠️ 装饰红只有 `#D5001C` 一种；链接永远用微信蓝，不改成红色。

## 3. 字体

- 中文正文/标题：`-apple-system,'PingFang SC','Microsoft YaHei',sans-serif`
- 等宽（眉头/页脚/序号/图号/英文胶囊）：`'JetBrains Mono','SF Mono',Menlo,Consolas,'Courier New',monospace`
- ⚠️ 字体名在 `style="..."` 内一律**单引号**，双引号会提前闭合 style 属性（致命坑）

## 4. 版式基准

- 正文 15px / line-height 1.95 / letter-spacing .02em / 段距 16px
- 大标题 40px / 900 / 行高 1.3 / 字距 2px，`//` 断行分黑红
- 眉题 11px 等宽红 / 字距 3px
- 章节序号 31px 等宽粗红；小节标题 19px / 800 墨黑，两者**基线对齐**，上方 1px 细线 + 24px 留白
- 宣言 25px / 900 / 行高 1.6
- 引用 14.5px / 行高 2.0；金句卡大字 20px / 700，副句 12.5px 白 80%

## 5. 组件规格（自上而下）

1. **页头**：`+` 栏目 `NO. XX` `+` 一行（等宽小字）→ 2px 黑下划线 → 16px 空 → 10px 黑带 → 3px 红带
2. **网点条**：高 58px，`radial-gradient(circle,#262626 1.3px,transparent 1.4px)` / `background-size:8px 8px`，占 62% 宽；右侧两行 9.5px 等宽灰字右对齐
3. **引用框**：1px `#ECECEC` 边 + 左 3px 红线 + `#FDFDFD` 底 + 16/18px 内边距
4. **金句卡**：红底、24px 内边距，无圆角
5. **图片 / GIF**：全宽或双列各 50%（左右各 5px 间距），1px 细框；图注居中 10.5px，`图 N` 等宽红粗 + ` ｜ ` + 灰字；连续两张自动成组
6. **页脚**：10px 黑带 → 3px 红带 → 左右两段等宽小字（左：栏目；右：`N IMGS / CANVAS · SIGNAL RED`，N 自动统计）

## 6. 正文配图（找图优先，GPT Image 2 兜底）

1. **先按段落主题网上找图**：为每个需要视觉的段落提炼「主体 + 场景 + 情绪」的检索词，搜索可合规使用的真实图片。优先现场图、实物图、截图这类有证据感的图；注意版权与来源，存疑不用。
2. **找不到合适的，再生成**：用 GPT Image 2 生成。API 在 [luminaapis.com](https://luminaapis.com) 申请，密钥放环境变量 `LUMINA_API_KEY`，绝不写进文章、日志或仓库。
3. 一张图只讲一句话，讲不完就拆图；图中文字只留标题与 3–6 个短节点，禁止长段中文、密集表格、平台水印和无关 logo。
4. 生成后必须真看：文字是否正确、结构是否完整、缩小后是否可读；有问题只提一个定向修改，再生成复检。
5. 成图移入文章目录 `img/`，Markdown 用 `![图注](img/01.png)` 引用；上传 mmbiz 后写进 `images.json` 并重新渲染。

## 7. 封面（集成 culture-fragment-poster-engine）

封面审美强制走本仓库集成的 [culture-fragment-poster-engine](references/culture-fragment-poster-engine/SKILL.md)（视觉基因 → 海报方向 → 精简提示词）：

1. 先读该规范，从主题提炼 2–4 个视觉基因，生成一条最有力的封面方向；不堆多方案。
2. 封面为原生图文封面：把文章 `# 标题` 逐字放进提示词作为主标题；2.35:1 横图，核心标题落在中央 42.6% 宽度安全区。
3. 生成工具默认 GPT Image 2（`LUMINA_API_KEY`，见 luminaapis.com）；无 API 时回退 `$imagegen` 内置模式。提示词保持紧凑（默认 <1200 字符）。
4. 中文标题必须人工检查；完整横图、中央 1:1 裁切、消息列表缩略图任一不可读都不能上传。成图存 `img/cover.png` 并 `upload_thumb`。

## 8. 视频 → GIF（集成 seedance-prompt-skill）

需要动态视觉时（流程演示、产品动态、氛围镜头），强制走集成的 [seedance-prompt-skill](references/seedance-prompt-skill/SKILL.md)：

1. 按该规范写 Seedance 2.0 结构化提示词（时间戳分镜、画幅比、禁止项声明），在即梦平台生成视频。
2. 视频用 ffmpeg 转 GIF 再进文章：`ffmpeg -i in.mp4 -r 12 -vf "scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" out.gif`（控制时长 ≤8s、体积 ≤5MB）。
3. GIF 作为配图插入：`![图注](img/01.gif)`，走同一条图注/双列规则；微信正文不支持 `<video>`，一律转 GIF。
4. 无合适动态需求就不做视频，不为凑数生成。

## 9. 反 AI slop（集成 less-ai-tone）

写作与成稿清理强制走 [references/less-ai-tone.md](references/less-ai-tone.md)（白名单式去 AI 味）。排版层面同样守底线：无 emoji、无紫/霓虹/渐变、中文用「」引号、强调靠字重与单一红。文案不改框架、不增删观点与事实。

---

本 skill 只内置 `render.py` 这一种排版风格。要换风格自己 fork 一份改配色/组件即可。
