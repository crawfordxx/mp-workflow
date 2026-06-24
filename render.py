#!/usr/bin/env python3
"""
技术 markdown 风 公众号渲染器 —— 把 markdown 排成微信公众号可直接粘贴的内联 HTML。
DNA：克制干净 · 中文序号标题(一、二、三) · 行内代码浅灰胶囊 · One Dark 深色代码块 · markdown 引用块 ·
     正文 #2B2B2B / 行距 1.8 / 字距 0.02em · 微信蓝链接 #576B95。强调色用品牌朱红(深) #C0431F。
微信约束：纯内联 <section>，font-family 字体名用单引号；无 JS/class/外链 CSS/@font-face/负 margin。

用法: python3 render.py <article.md> [--images images.json] [-o content.html]
                        [--preview preview.html] [--title "标题"]
                        [--brand "公众号名"] [--tagline "一行描述"] [--site "yoursite.com"]
"""

import re
import json
import argparse

INK = "#1A1A1A"  # 标题
BODY = "#2B2B2B"  # 正文（仿 rgb(43,43,43)）
MUTE = "#6E6E6E"  # 图注
ACCENT = "#C0431F"  # 品牌朱红(深)：序号 / 行内代码字 / 重点（白底浅灰底均 ≥4.5:1）
LINK = "#576B95"  # 微信链接蓝
LINE = "#ECECEC"
QUOTE_BG = "#F7F7F8"
INLINE_BG = "#F2F2F3"  # ≈ rgba(27,31,35,0.05) on white
CODE_BG = "#282C34"  # One Dark
CODE_BAR = "#21252B"
CODE_TX = "#ABB2BF"
CODE_YEL = "#E6C07B"
SANS = "-apple-system,'PingFang SC','Microsoft YaHei',sans-serif"
MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,monospace"
ORD = "〇一二三四五六七八九十"


def cn_ord(k):
    return ORD[k] if 0 < k <= 10 else str(k)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(t):
    t = esc(t)
    # 链接
    t = re.sub(
        r"\[(.+?)\]\((.+?)\)",
        lambda m: f'<span style="color:{LINK};">{m.group(1)}</span>',
        t,
    )
    # 全角括号里的英文/项目名 → 行内代码胶囊
    t = re.sub(
        r"（([A-Za-z0-9][\w .\-/+]*)）",
        lambda m: (
            f'<code style="font-family:{MONO};font-size:14px;color:{ACCENT};'
            f'background:{INLINE_BG};border-radius:4px;padding:1px 6px;">{m.group(1)}</code>'
        ),
        t,
    )
    # 重点高亮
    t = re.sub(
        r"==(.+?)==",
        lambda m: (
            f'<strong style="color:{ACCENT};font-weight:600;">{m.group(1)}</strong>'
        ),
        t,
    )
    # 普通强调（保持冷静：粗体墨黑，不上色）
    t = re.sub(
        r"\*\*(.+?)\*\*",
        lambda m: f'<strong style="color:{INK};font-weight:600;">{m.group(1)}</strong>',
        t,
    )
    return t


def cap(alt):
    if not alt:
        return ""
    return (
        f'<section style="font-size:13px;color:{MUTE};text-align:center;margin-top:8px;">'
        f"{esc(alt)}</section>"
    )


def render(md, title="", images=None, brand="", tagline="", site=""):
    images = images or {}
    lines = md.split("\n")
    o = []
    o.append(
        f'<section style="font-family:{SANS};font-size:16px;color:{BODY};'
        f'line-height:1.8;letter-spacing:.02em;word-break:break-word;">'
    )
    sec = 0
    pick = 0
    i = 0
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        # PROMPT / 代码 → One Dark 深色代码块
        if s.startswith("```"):
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            body = "<br/>".join(esc(x) for x in buf)
            o.append(
                f'<section style="margin:22px 0;border-radius:6px;overflow:hidden;">'
                f'<section style="background:{CODE_BAR};padding:9px 14px;color:{CODE_YEL};font-size:12px;'
                f'font-family:{MONO};letter-spacing:.5px;">PROMPT · 复制这段发给你的 AI</section>'
                f'<section style="background:{CODE_BG};padding:14px 16px;font-family:{MONO};'
                f'font-size:13px;line-height:1.85;color:{CODE_TX};">{body}</section></section>'
            )
            continue
        # 图片
        m = re.match(r"!\[(.*?)\]\((.*?)\)", s)
        if m:
            alt, path = m.group(1), m.group(2)
            url = images.get(path, path)
            o.append(
                f'<section style="margin:22px 0;"><img src="{url}" '
                f'style="max-width:100%;display:block;margin:0 auto;border-radius:6px;border:1px solid {LINE};"/>'
                f"{cap(alt)}</section>"
            )
            i += 1
            continue
        # 分隔
        if re.fullmatch(r"-{3,}", s):
            o.append(
                f'<section style="border-top:1px solid {LINE};margin:30px 0;"></section>'
            )
            i += 1
            continue
        if s.startswith("# "):
            i += 1
            continue
        # 项目要点：数字序号粗体小标题（扁平，无卡片）
        if s.startswith("### "):
            pick += 1
            h = inline(s[4:])
            o.append(
                f'<section style="margin:30px 0 12px;font-size:17px;font-weight:700;color:{INK};line-height:1.5;">'
                f'<span style="color:{ACCENT};font-family:{MONO};margin-right:8px;">{pick:02d}</span>{h}</section>'
            )
            i += 1
            continue
        # 小节：中文序号标题 + 底部细线
        if s.startswith("## "):
            sec += 1
            h = inline(s[3:])
            o.append(
                f'<section style="margin:38px 0 18px;padding-bottom:10px;border-bottom:1px solid {LINE};'
                f'font-size:19px;font-weight:700;color:{INK};line-height:1.5;">'
                f'<span style="color:{ACCENT};">{cn_ord(sec)}、</span>{h}</section>'
            )
            i += 1
            continue
        # 引用 → markdown 引用块（浅灰底 + 左灰条）
        if s.startswith("> "):
            q = inline(s[2:])
            o.append(
                f'<section style="margin:22px 0;background:{QUOTE_BG};border-left:3px solid #D5D5D8;'
                f'padding:14px 18px;color:#5A5A5A;font-size:16px;line-height:1.75;">{q}</section>'
            )
            i += 1
            continue
        # 列表
        if s.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(inline(lines[i].strip()[2:]))
                i += 1
            rows = "".join(
                f'<section style="display:flex;align-items:flex-start;margin:0 0 11px;">'
                f'<section style="flex:none;color:{ACCENT};font-weight:700;margin-right:9px;line-height:1.8;">·</section>'
                f'<section style="flex:1;line-height:1.8;color:{BODY};">{it}</section></section>'
                for it in items
            )
            o.append(f'<section style="margin:16px 0;">{rows}</section>')
            continue
        # 段落
        txt = inline(s)
        o.append(f'<p style="margin:16px 0;line-height:1.8;color:{BODY};">{txt}</p>')
        i += 1

    # 文末品牌卡（可选）—— 只有配了 brand 或 site 才渲染
    if brand or site:
        card = [
            f'<section style="margin:32px 0 0;background:{QUOTE_BG};border-radius:8px;padding:18px 20px;">'
        ]
        if brand:
            card.append(
                f'<section style="font-size:16px;font-weight:700;color:{INK};margin-bottom:4px;">{esc(brand)}</section>'
            )
        if tagline:
            card.append(
                f'<section style="font-size:14px;color:#5A5A5A;line-height:1.7;">{esc(tagline)}</section>'
            )
        if site:
            card.append(
                f'<section style="font-size:14px;color:{LINK};font-weight:600;margin-top:8px;'
                f'font-family:{MONO};">{esc(site)}</section>'
            )
        card.append("</section>")
        o.append("".join(card))
    o.append("</section>")
    return "".join(o)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--images")
    ap.add_argument("-o", default="content.html")
    ap.add_argument("--preview")
    ap.add_argument("--title")
    ap.add_argument("--brand", default="")
    ap.add_argument("--tagline", default="")
    ap.add_argument("--site", default="")
    a = ap.parse_args()
    images = json.load(open(a.images, encoding="utf-8")) if a.images else {}
    md = open(a.md, encoding="utf-8").read()
    mt = re.search(r"^#\s+(.+)$", md, re.M)
    title = a.title or (mt.group(1) if mt else "")
    html = render(
        md, title=title, images=images, brand=a.brand, tagline=a.tagline, site=a.site
    )
    open(a.o, "w", encoding="utf-8").write(html)
    print("content ->", a.o, len(html), "bytes")
    if a.preview:
        byline = a.brand or "公众号"
        page = (
            f'<!doctype html><html><head><meta charset="utf-8">'
            f"<style>body{{margin:0;background:#d8d8d8;}}"
            f".ph{{max-width:414px;margin:0 auto;background:#fff;min-height:100vh;padding:24px 20px 44px;}}"
            f".tt{{font-family:{SANS};font-size:22px;font-weight:800;color:{INK};line-height:1.45;margin:0 0 8px;}}"
            f".mt{{font-size:13px;color:{MUTE};margin:0 0 16px;padding-bottom:14px;border-bottom:1px solid #eee;}}</style></head>"
            f'<body><div class="ph"><div class="tt">{esc(title)}</div>'
            f'<div class="mt">{esc(byline)} · 今天</div>{html}</div></body></html>'
        )
        open(a.preview, "w", encoding="utf-8").write(page)
        print("preview ->", a.preview)
