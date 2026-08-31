#!/usr/bin/env python3
"""
FIELD NOTE 杂志风 公众号渲染器 —— 把成品文稿排成微信公众号可直接粘贴的内联 HTML。
DNA：黑 × 白 × 信号红 · 等宽英文眉头/页脚 · 超大双色标题 · 半调网点装饰条 ·
     自动编号章节（01 02 …）· 红边线引用框 · 红底白字金句卡 · 自动图号图片（单图全宽/双图并排）。
微信约束：纯内联 <section>/<table>；font-family 字体名用单引号；无 class/JS/外链 CSS/负 margin。

用法: python3 render.py article.md [-o content.html] [--preview preview.html] [--title "标题"]
                [--images images.json] [--issue "NO. 01"] [--column "..."] [--eyebrow "..."]
                [--tag "..."] [--footer-left "..."] [--footer-right "..."]

markdown 方言（在 SKILL.md 有完整说明）：
  --- frontmatter: issue / column / eyebrow / tag / footer_left / footer_right ---
  # 大标题        支持 `//` 断行 与 ==红字==
  ## 小节标题     自动编号 01 02 03 …
  > 引用          红左边线引用框（连续行合并）
  >> 金句         红底白字卡：第一行为大字，其余行为小字
  !! 宣言         超大粗体收尾金句（连续行合并，支持 ==红==）
  ![图注](路径)   自动图号「图 N」；连续两个自动并排双列
  ==红字==  ^^红底白字^^  **粗体**  `等宽胶囊`
"""

import argparse
import json
import os
import re
import sys
from html import escape as html_escape
from urllib.parse import urlparse

# ---- 设计 token（完整规范见 DESIGN.md）----
RED = "#D5001C"          # 信号红：序号/眉线/标题红字/强调
INK = "#1A1A1A"          # 标题墨黑
BODY = "#2E2E2E"         # 正文
MUTE = "#9A9A9A"         # 弱文字/页脚
LINE = "#E8E8E8"         # 细线
DARK = "#111111"         # 黑条
PINK_BG = "#FBE9EA"      # 浅粉高亮底
FRAME = "#D8D8D8"        # 图片细框
LINK = "#576B95"         # 微信链接蓝
SANS = "-apple-system,'PingFang SC','Microsoft YaHei',sans-serif"
MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,'Courier New',monospace"

FIG_PRE = "图"           # 图号前缀
FIG_DIV = " | "          # 图注分隔


def esc(t):
    return html_escape(str(t), quote=False)


def _span(style):
    return lambda m: '<span style="%s">%s</span>' % (style, m.group(1))


def _link(m):
    url, text = m.group(2), m.group(1)
    if not url.lower().startswith(("http://", "https://")):
        return text  # 非 http(s) 链接只保留文字，丢弃 URL
    return '<a href="%s" style="color:%s;text-decoration:none;">%s</a>' % (url, LINK, text)


def inline(text, plain_red=False):
    """行内格式：`码` → [链](url) → ^^红底白字^^ → ==红== → **粗**。plain_red 时 == 不带底(用于大标题)。"""
    t = esc(text)
    t = re.sub(r"`([^`]+)`", _span(
        "font-family:%s;font-size:13px;background:#F4F4F4;color:%s;padding:1px 5px;border-radius:3px;"
        % (MONO, RED)), t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", _link, t)
    t = re.sub(r"\^\^(.+?)\^\^", _span(
        "background:%s;color:#FFFFFF;padding:2px 5px;" % RED), t)
    red_style = ("color:%s;" % RED) if plain_red else (
        "color:%s;background:%s;padding:1px 4px;" % (RED, PINK_BG))
    t = re.sub(r"==(.+?)==", _span(red_style), t)
    t = re.sub(r"\*\*(.+?)\*\*", _span("font-weight:700;color:%s;" % INK), t)
    return t


# ---------------- 块解析 ----------------

def parse_frontmatter(text):
    """返回 (meta, 剩余正文)。frontmatter 为 --- 围栏内的 key: value 行。"""
    meta, body = {}, text
    if text.lstrip().startswith("---"):
        parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.M)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                line = line.strip()
                if not line or ":" not in line:
                    continue
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip().strip('"').strip("'")
            body = parts[2]
    return meta, body


IMAGE_RE = re.compile(r"^!\[(.*)\]\((.+)\)\s*$")


def parse_blocks(body):
    """把正文切成 (kind, payload) 块列表。"""
    lines = body.splitlines()
    blocks, i, n = [], 0, len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith(">> "):
            buf = []
            while i < n and lines[i].strip().startswith(">> "):
                buf.append(lines[i].strip()[3:].strip())
                i += 1
            blocks.append(("redcard", buf))
        elif s.startswith("> "):
            buf = []
            while i < n and lines[i].strip().startswith("> ") and not lines[i].strip().startswith(">> "):
                buf.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("quote", buf))
        elif s.startswith("!! "):
            buf = []
            while i < n and lines[i].strip().startswith("!! "):
                buf.append(lines[i].strip()[3:].strip())
                i += 1
            blocks.append(("manifesto", buf))
        elif s.startswith("```"):
            lang = s[3:].strip() or "code"
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i].rstrip())
                i += 1
            i += 1  # 跳过收尾 ```
            blocks.append(("fence", (lang, buf)))
        elif s.startswith("## "):
            blocks.append(("h2", s[3:].strip()))
            i += 1
        elif s.startswith("# "):
            blocks.append(("h1", s[2:].strip()))
            i += 1
        elif IMAGE_RE.match(s):
            group = []
            while i < n and IMAGE_RE.match(lines[i].strip()):
                cap, path = IMAGE_RE.match(lines[i].strip()).groups()
                group.append((cap.strip(), path.strip()))
                i += 1
            blocks.append(("images", group))
        elif s.startswith("- "):
            buf = []
            while i < n and lines[i].strip().startswith("- "):
                buf.append(lines[i].strip()[2:].strip())
                i += 1
            blocks.append(("list", buf))
        else:
            buf = [s]
            i += 1
            while i < n:
                nxt = lines[i].strip()
                if (not nxt or nxt.startswith(("#", ">", "!! ", "- ")) or IMAGE_RE.match(nxt)):
                    break
                buf.append(nxt)
                i += 1
            blocks.append(("p", " ".join(buf)))
    return blocks


# ---------------- 组件渲染 ----------------

def p_body(html):
    return '<p style="font-size:15px;color:%s;line-height:1.95;letter-spacing:.02em;margin:0 0 16px;">%s</p>' % (BODY, html)


def mono_small(text, color=MUTE, align="left"):
    """text 必须是已转义/受控内容（调用方先 esc，允许内嵌 <br/>）。"""
    return ('<p style="font-family:%s;font-size:9.5px;color:%s;letter-spacing:2px;margin:0;'
            'text-align:%s;line-height:1.9;">%s</p>' % (MONO, color, align, text))


def bar(height, color, top=0):
    m = "margin-top:%dpx;" % top if top else ""
    return '<section style="height:%dpx;background:%s;%s"></section>' % (height, color, m)


def render_eyebrow(text):
    return ('<p style="font-family:%s;font-size:11px;color:%s;letter-spacing:3px;line-height:1.9;'
            'margin:0 0 14px;">%s</p>') % (MONO, RED, esc(text))


def render_header(meta):
    col = esc(meta.get("column", "FIELD NOTE"))
    issue = esc(meta.get("issue", "NO. 01"))
    td = 'style="padding:0;vertical-align:middle;"'
    head = (
        '<table style="border-collapse:collapse;width:100%%;" cellpadding="0" cellspacing="0"><tr>'
        '<td %s><span style="font-family:%s;font-size:12px;font-weight:700;color:%s;">+</span></td>'
        '<td style="padding:0 0 0 8px;">%s</td>'
        '<td %s>%s</td>'
        '<td style="padding:0 0 0 8px;"><span style="font-family:%s;font-size:12px;font-weight:700;color:%s;">+</span></td>'
        "</tr></table>"
    ) % (td, MONO, RED, mono_small(col, "#3A3A3A"), td.replace("padding:0;", 'padding:0;text-align:right;'),
         mono_small(issue, RED, "right"), MONO, RED)
    return (
        '<section style="margin:0 0 34px;">'
        '<section style="padding:0 0 7px;border-bottom:2px solid %s;">%s</section>'
        "%s%s%s</section>"
    ) % (DARK, head, bar(10, DARK, 16), bar(3, RED, 3), "")


def render_title(text):
    parts = [inline(seg, plain_red=True) for seg in re.split(r"\s*//\s*", text)]
    inner = "<br/>".join(parts)
    return ('<section style="margin:0 0 24px;">'
            '<p style="font-size:40px;font-weight:900;color:%s;line-height:1.3;letter-spacing:2px;margin:0;">%s</p>'
            "</section>") % (INK, inner)


def render_halftone(meta):
    tag_lines = "<br/>".join(esc(x.strip()) for x in meta.get("tag", "").split("|") if x.strip())
    dots = ('<section style="height:58px;'
            'background-image:radial-gradient(circle,#262626 1.3px,transparent 1.4px);'
            'background-size:8px 8px;"></section>')
    tag_html = mono_small(tag_lines, MUTE, "right") if tag_lines else ""
    return (
        '<table style="border-collapse:collapse;width:100%%;margin:0 0 28px;" cellpadding="0" cellspacing="0"><tr>'
        '<td style="width:62%%;padding:0;vertical-align:bottom;">%s</td>'
        '<td style="padding:0 0 2px 10px;vertical-align:bottom;">%s</td>'
        "</tr></table>"
    ) % (dots, tag_html)


def render_fence(lang, code_lines):
    """FIELD NOTE 风格代码块：黑底、等宽浅字、灰标签行。微信安全（无 pre 依赖，手动换行）。"""
    lines_html = "<br/>".join(
        esc(line).replace(" ", "&nbsp;") if line else "&nbsp;" for line in code_lines
    )
    label = mono_small(esc(lang.upper()) + " · 可直接复制", MUTE)
    return (
        '<section style="background:%s;padding:14px 16px 12px;margin:22px 0;">'
        "%s"
        '<section style="font-family:%s;font-size:12.5px;color:#E8E8E8;line-height:1.9;' 
        'letter-spacing:0;word-break:break-all;margin:6px 0 0;">%s</section></section>'
    ) % (DARK, label, MONO, lines_html)


def render_h2(num, title):
    return (
        '<section style="border-top:1px solid %s;margin:38px 0 20px;padding-top:24px;">'
        '<table style="border-collapse:collapse;width:100%%;" cellpadding="0" cellspacing="0"><tr>'
        '<td style="width:58px;padding:0;vertical-align:baseline;">'
        '<span style="font-family:%s;font-size:31px;font-weight:700;color:%s;line-height:1.15;letter-spacing:1px;">%02d</span></td>'
        '<td style="padding:0;vertical-align:baseline;">'
        '<span style="font-size:19px;font-weight:800;color:%s;line-height:1.5;">%s</span></td>'
        "</tr></table></section>"
    ) % (LINE, MONO, RED, num, INK, inline(title))


def render_quote(lines):
    ps = "".join('<p style="font-size:14.5px;color:#3E3E3E;line-height:2.0;margin:0 0 %s;">%s</p>'
                 % ("0;" if idx == len(lines) - 1 else "9px;", inline(x))
                 for idx, x in enumerate(lines))
    return ('<section style="border:1px solid #ECECEC;border-left:3px solid %s;background:#FDFDFD;'
            'padding:16px 18px;margin:22px 0;">%s</section>') % (RED, ps)


def render_redcard(lines):
    main = ('<p style="font-size:20px;font-weight:700;color:#FFFFFF;line-height:1.75;'
            'letter-spacing:.5px;margin:0;">%s</p>') % inline(lines[0])
    sub = ""
    if len(lines) > 1:
        sub = ('<p style="font-size:12.5px;color:rgba(255,255,255,.8);letter-spacing:1px;'
               'line-height:1.9;margin:14px 0 0;">%s</p>') % inline("<br/>".join(lines[1:]))
    return '<section style="background:%s;padding:26px 24px;margin:24px 0;">%s%s</section>' % (RED, main, sub)


def render_manifesto(lines):
    inner = "<br/>".join(inline(x, plain_red=True) for x in lines)
    return ('<section style="margin:40px 0 24px;">'
            '<p style="font-size:25px;font-weight:900;color:%s;line-height:1.6;letter-spacing:1px;margin:0;">%s</p>'
            "</section>") % (INK, inner)


def render_list(items):
    out = []
    for it in items:
        out.append('<p style="font-size:15px;color:%s;line-height:1.95;margin:0 0 10px;">'
                   '<span style="color:%s;font-weight:700;margin-right:8px;">·</span>%s</p>' % (BODY, RED, inline(it)))
    return "".join(out)


def render_footer(meta, n_imgs):
    left = meta.get("footer_left") or meta.get("column", "FIELD NOTE")
    left = left.replace(" / ", " · ")
    right = meta.get("footer_right") or ("%d IMGS / CANVAS · SIGNAL RED" % n_imgs)
    return (
        '<section style="margin:46px 0 0;">'
        "%s%s"
        '<table style="border-collapse:collapse;width:100%%;margin-top:10px;" cellpadding="0" cellspacing="0"><tr>'
        '<td style="padding:0;">%s</td>'
        '<td style="padding:0;text-align:right;">%s</td>'
        "</tr></table></section>"
    ) % (bar(10, DARK), bar(3, RED, 3), mono_small(esc(left)), mono_small(esc(right)))


# ---------------- 图片 ----------------

def resolve_src(path, images_map, warnings):
    if path in images_map:
        return images_map[path]
    raw = str(path)
    if urlparse(raw).scheme in ("http", "https"):
        return raw
    if os.path.exists(raw):
        warnings.append("图片走本地路径(仅预览可用，发布前必须 upload_img 并写入 images.json): %s" % raw)
        return raw
    warnings.append("图片未在 images.json 且本地不存在: %s" % raw)
    return raw


def img_tag(src, dupe=False):
    return ('<img src="%s" alt="" style="display:block;width:100%%;height:auto;'
            'border:1px solid %s;"/>' % (esc_attr_keep(src), FRAME))


def esc_attr_keep(url):
    return html_escape(str(url), quote=True)


def caption_p(num, cap):
    return ('<p style="font-family:%s;font-size:10.5px;color:%s;letter-spacing:1px;'
            'text-align:center;line-height:1.9;margin:8px 0 0;">'
            '<span style="color:%s;font-weight:700;">%s %d</span>%s%s</p>'
            ) % (MONO, MUTE, RED, FIG_PRE, num, esc(FIG_DIV), inline(cap))


def render_images(group, counter, images_map, warnings):
    cells = []
    for gi, (cap, path) in enumerate(group):
        counter[0] += 1
        src = resolve_src(path, images_map, warnings)
        img = img_tag(src)
        cap_html = caption_p(counter[0], cap)
        if len(group) == 2:
            pad = "0 5px 0 0;" if gi == 0 else "0 0 0 5px;"
            cells.append('<td style="width:50%%;padding:%s;vertical-align:top;">%s%s</td>' % (pad, img, cap_html))
        else:
            cells.append('<section style="margin:24px 0;">%s%s</section>' % (img, cap_html))
    if len(group) == 2:
        return ('<table style="border-collapse:collapse;width:100%%;margin:24px 0;" cellpadding="0" cellspacing="0">'
                "<tr>%s</tr></table>") % "".join(cells)
    return "".join(cells)


# ---------------- 组装 ----------------

def render_article(meta, blocks, images_map):
    warnings, out, counter, num = [], [], [0], 0
    seen_h1 = 0
    out.append(render_header(meta))
    if meta.get("eyebrow"):
        out.append(render_eyebrow(meta["eyebrow"]))
    for kind, payload in blocks:
        if kind == "h1":
            seen_h1 += 1
            if seen_h1 > 1:
                warnings.append("多个 # 大标题，仅第一个生效")
                continue
            out.append(render_title(payload))
            out.append(render_halftone(meta))
        elif kind == "h2":
            num += 1
            out.append(render_h2(num, payload))
        elif kind == "p":
            out.append(p_body(inline(payload)))
        elif kind == "quote":
            out.append(render_quote(payload))
        elif kind == "redcard":
            out.append(render_redcard(payload))
        elif kind == "fence":
            out.append(render_fence(payload[0], payload[1]))
        elif kind == "manifesto":
            out.append(render_manifesto(payload))
        elif kind == "list":
            out.append(render_list(payload))
        elif kind == "images":
            if len(payload) > 2:
                warnings.append("连续图片超过 2 张，按单图全宽逐张渲染: %d 张" % len(payload))
            out.append(render_images(payload, counter, images_map, warnings))
    if seen_h1 == 0:
        warnings.append("未找到 # 大标题，页头网点装饰条将缺省")
    out.append(render_footer(meta, counter[0]))
    return "".join(out), warnings, counter[0]


def build_preview(content_html, title):
    bar_html = (
        '<div class="bar"><b>%s</b>'
        '<button onclick="copyHtml()">复制 HTML</button></div>'
    ) % html_escape(title, quote=False)
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>预览 · %s</title>"
        "<style>"
        "body{margin:0;background:#EFEFEF;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;}"
        ".bar{position:sticky;top:0;background:#111;color:#fff;padding:10px 14px;display:flex;align-items:center;gap:10px;z-index:9;}"
        ".bar b{font-size:13px;font-weight:600;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}"
        ".bar button{background:#D5001C;border:0;color:#fff;font-size:12px;padding:7px 16px;border-radius:4px;cursor:pointer;}"
        ".phone{max-width:414px;margin:18px auto 40px;background:#fff;padding:18px 16px 36px;box-shadow:0 1px 6px rgba(0,0,0,.08);}"
        "#content *{max-width:100%%;}"
        ".tip{text-align:center;color:#999;font-size:11px;margin:0 0 12px;}"
        "</style></head><body>"
        "%s"
        '<p class="tip">手机宽度预览 · 复制后粘贴到公众号后台编辑器</p>'
        '<div class="phone"><div id="content">%s</div></div>'
        "<script>"
        "function copyHtml(){var h=document.getElementById('content').innerHTML;"
        "if(navigator.clipboard&&navigator.clipboard.writeText){"
        "navigator.clipboard.writeText(h).then(function(){flash('已复制')},function(){fb(h)});}else{fb(h);}}"
        "function fb(h){var t=document.createElement('textarea');t.value=h;document.body.appendChild(t);"
        "t.select();document.execCommand('copy');document.body.removeChild(t);flash('已复制');}"
        "function flash(m){var b=document.querySelector('.bar button');var o=b.textContent;"
        "b.textContent=m;setTimeout(function(){b.textContent=o},1200);}"
        "</script></body></html>"
    ) % (html_escape(title, quote=False), bar_html, content_html)


DEFAULTS = {"issue": "NO. 01", "column": "FIELD NOTE", "eyebrow": "", "tag": "",
            "footer_left": "", "footer_right": ""}


def apply_cli_overrides(meta, args):
    mapping = {"issue": args.issue, "column": args.column, "eyebrow": args.eyebrow,
               "tag": args.tag, "footer_left": args.footer_left, "footer_right": args.footer_right}
    merged = dict(DEFAULTS)
    merged.update({k: v for k, v in meta.items() if k in DEFAULTS})
    unknown = [k for k in meta if k not in DEFAULTS]
    if unknown:
        print("⚠️  忽略未知 frontmatter 字段: %s" % ", ".join(sorted(unknown)))
    for k, v in mapping.items():
        if v:
            merged[k] = v
    return merged


def load_images_map(path):
    if not path:
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("images.json 顶层必须是对象")
        return {str(k): str(v) for k, v in data.items()}
    except (OSError, ValueError) as exc:
        sys.exit("✗ 读取 images.json 失败: %s" % exc)


def write_file(path, content):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    except OSError as exc:
        sys.exit("✗ 写入 %s 失败: %s" % (path, exc))


def read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError as exc:
        sys.exit("✗ 读取 %s 失败: %s" % (path, exc))


def plain_title(text):
    t = re.sub(r"\s*//\s*", " ", text)
    return re.sub(r"==|\*\*|\^\^|`", "", t).strip()


def main():
    ap = argparse.ArgumentParser(description="FIELD NOTE 杂志风公众号渲染器")
    ap.add_argument("article", help="输入 markdown 文稿")
    ap.add_argument("-o", default="content.html", help="输出内联 HTML（默认 content.html）")
    ap.add_argument("--preview", default=None, help="同时输出手机宽预览页")
    ap.add_argument("--title", default=None, help="预览页标题（默认取 # 大标题）")
    ap.add_argument("--images", default=None, help="images.json：{本地路径: mmbiz URL}")
    ap.add_argument("--issue", default=None)
    ap.add_argument("--column", default=None)
    ap.add_argument("--eyebrow", default=None)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--footer-left", default=None)
    ap.add_argument("--footer-right", default=None)
    args = ap.parse_args()

    meta, body = parse_frontmatter(read_file(args.article))
    meta = apply_cli_overrides(meta, args)
    blocks = parse_blocks(body)
    titles = [p for k, p in blocks if k == "h1"]
    title = args.title or (plain_title(titles[0]) if titles else "未命名文章")

    content, warnings, n_imgs = render_article(meta, blocks, load_images_map(args.images))
    write_file(args.o, content)
    print("✓ 已渲染 %s（章节 %d · 图片 %d · 标题: %s）"
          % (args.o, len([1 for k, _ in blocks if k == "h2"]), n_imgs, title))
    for w in warnings:
        print("⚠️  %s" % w)

    if args.preview:
        write_file(args.preview, build_preview(content, title))
        print("✓ 已输出预览 %s（浏览器打开后点「复制 HTML」粘贴到公众号后台）" % args.preview)


if __name__ == "__main__":
    main()
