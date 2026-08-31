# mp-workflow · 公众号创作工作流

一个自包含的微信公众号创作管线：**选题 → 原生写作 → 配图 → 封面 → 排版 → 直建草稿**。排版风格锁定为「FIELD NOTE 黑 × 红杂志风」，一条命令把成稿变成公众号后台可直接粘贴的版式。

![排版风格预览](docs/screenshot.png)

## 它能做什么

- **原生写作**：写作与改稿强制走集成的去 AI 味规范（lieflat-less-ai-tone），只动规则命中的 AI 痕迹，不改框架、不增删事实
- **正文配图**：先按段落主题网上找真实图片，找不到合适的再用 GPT Image 2 生成（[luminaapis.com](https://luminaapis.com) 申请 API）
- **封面**：内置 Culture Fragment Poster Engine 审美规范，把标题逐字排进 2.35:1 海报
- **动效**：需要动态视觉时按 seedance-prompt-skill 生成视频，转 GIF 嵌入文章
- **排版**：markdown 一键渲染为微信可粘贴的内联 HTML，附手机宽预览（带「复制 HTML」按钮）
- **发布**：上传图片素材、校验草稿、调用微信 API 直建草稿，发表仍由人工在后台确认

## 快速开始

```bash
# 把成稿排成 FIELD NOTE 版式（含手机宽预览）
python3 render.py article.md --images images.json -o content.html --preview preview.html

# 创建草稿（需先完成下方 IP 白名单配置）
export WECHAT_APPID=<AppID> WECHAT_SECRET=<AppSecret>
python3 publish.py validate_draft draft.json
python3 publish.py create_draft draft.json
```

## 配置：IP 白名单（发布前一次性设置）

调用微信 API 的机器，出口 IP 必须在公众号白名单里，否则报 `40164 invalid ip`：

1. 本机先运行 `python3 publish.py myip`，微信会回显你的出口公网 IP
2. 打开微信公众号后台 [mp.weixin.qq.com](https://mp.weixin.qq.com) → 设置与开发 → 安全中心 → IP 白名单，把回显 IP 原样填入
3. 修改白名单需要公众号管理员扫码确认；家庭宽带动态 IP 变化后要重新添加

> AppID / AppSecret 从 [developers.weixin.qq.com](https://developers.weixin.qq.com) 获取。

写法、方言与完整管线见 [SKILL.md](SKILL.md)，视觉规范见 [DESIGN.md](DESIGN.md)。

## 致谢

本项目的部分能力来自以下开源项目，感谢作者：

- [lieflat-less-ai-tone](https://github.com/larashero3-dotcom/lieflat-less-ai-tone) — 基于 283 万字语料统计的去 AI 味写作规范，已集成为本工作流的强制写作与成稿清理标准
- [mono-color-skill](https://github.com/yanliudesign/mono-color-skill) — 单色编辑印刷视觉系统，本项目排版风格的灵感来源
- [culture-fragment-poster-engine](https://github.com/dacnay816y62-hub/culture-fragment-poster-engine) — 文化碎片海报引擎，已集成为封面审美规范
- [seedance-prompt-skill](https://github.com/songguoxs/seedance-prompt-skill) — Seedance 2.0 视频提示词规范，已集成为动效生成标准

## License

MIT
