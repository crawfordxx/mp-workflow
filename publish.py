#!/usr/bin/env python3
"""
公众号 · 自包含发布器 —— 直连微信公众号 API，不依赖任何外部 CLI。

账号信息全部走环境变量，仓库里不存任何凭据：
  WECHAT_APPID    你的公众号 AppID    （mp.weixin.qq.com → 设置与开发 → 基本配置）
  WECHAT_SECRET   你的公众号 AppSecret（同页面，开发者密码，永不入库）

子命令：
  python3 publish.py myip                   # 直接问微信"你看到我的出口 IP 是多少" → 打印要加白名单的 IP
  python3 publish.py token                 # 取 access_token，兼当"这台机器能不能发"的体检
  python3 publish.py upload_thumb <file>    # 传永久素材 → 打印 media_id（作封面 thumb_media_id）
  python3 publish.py upload_img   <file>    # 传正文图 → 打印 mmbiz url（填进 <img src> / images.json）
  python3 publish.py create_draft <draft.json>  # 建草稿 → 打印草稿 media_id

在 Mac / Windows 上跑法完全一样（纯 Python）。依赖：requests（缺则 `pip3 install requests`）。
"""

import os
import re
import sys
import json

try:
    import requests
except ImportError:
    sys.exit("缺 requests：先跑 `pip3 install requests`")

API = "https://api.weixin.qq.com/cgi-bin"

# 常见错误码 → 人话
HINTS = {
    40164: "出口公网 IP 不在白名单。把上面 errmsg 里回显的 IP 加进 "
    "mp.weixin.qq.com → 设置与开发 → 基本配置 → IP白名单（动态 IP 换了要重加）。",
    40001: "AppSecret 错或被重置。核对 echo $WECHAT_SECRET 与公众号后台一致。",
    41002: "缺 appid。先 export WECHAT_APPID=<你的公众号 AppID>。",
    45002: "草稿正文 > 20000 字符，精简 HTML 或拆多篇。",
    45004: "digest 太长（文档说 128 字，实测中文 ~120 字就超），压到 80-100 字。",
    40007: "media_id 非法，确认封面用的是 upload_thumb 返回的永久 media_id。",
}


def _appid():
    appid = os.environ.get("WECHAT_APPID")
    if not appid:
        sys.exit("缺 WECHAT_APPID 环境变量（你的公众号 AppID）。")
    return appid


def _creds():
    secret = os.environ.get("WECHAT_SECRET")
    if not secret:
        sys.exit("缺 WECHAT_SECRET 环境变量（AppSecret，由你提供，不入库）。")
    return _appid(), secret


def _check(data):
    """微信即便出错也回 HTTP 200，错误信息在 body 的 errcode 里。"""
    code = data.get("errcode", 0)
    if code:
        hint = HINTS.get(code, "")
        msg = f"微信 API 报错 errcode={code}: {data.get('errmsg', '')}"
        if hint:
            msg += f"\n→ {hint}"
        sys.exit(msg)
    return data


def myip():
    """直接问微信看到的出口 IP —— 唯一权威来源（ipify 等在沙箱/代理环境会不准）。

    技巧：微信先查 IP 白名单、再验 secret，所以哪怕 secret 是占位符也能逼出 40164。
    - 回 40164 → errmsg 里回显的 IP 就是要加进白名单的那个。
    - 回 40125/40001（secret 类报错）或拿到 token → 说明当前 IP 已在白名单，能发。
    """
    appid = _appid()
    secret = os.environ.get("WECHAT_SECRET", "probe_dummy_secret")
    r = requests.get(
        f"{API}/token",
        params={"grant_type": "client_credential", "appid": appid, "secret": secret},
        timeout=20,
    )
    data = r.json()
    code = data.get("errcode", 0)
    if code == 40164:
        m = re.search(
            r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])", data.get("errmsg", "")
        )
        ip = m.group(1) if m else "(没解析出，看下面原文)"
        print(f"❗ 当前出口 IP 未在白名单。要加进白名单的 IP：\n\n    {ip}\n")
        print("加到：mp.weixin.qq.com → 设置与开发 → 基本配置 → IP白名单")
        print(f"\n微信原文：{data.get('errmsg', '')}")
    elif code == 0:
        print("✅ IP 已在白名单 + 凭据有效，可直接发。")
    elif code in (40125, 40001, 40013):
        print("✅ IP 已在白名单（这台机器/这条网络能发）。")
        print(
            "   只是 secret 没配/不对，正式发前 export WECHAT_SECRET=<你的 AppSecret>。"
        )
    else:
        print(f"⚠️ 意外返回 errcode={code}: {data.get('errmsg', '')}")


def get_token():
    appid, secret = _creds()
    r = requests.get(
        f"{API}/token",
        params={"grant_type": "client_credential", "appid": appid, "secret": secret},
        timeout=20,
    )
    return _check(r.json())["access_token"]


def upload_thumb(path):
    """永久素材（type=image）→ media_id，作封面 thumb_media_id。"""
    token = get_token()
    with open(path, "rb") as f:
        r = requests.post(
            f"{API}/material/add_material",
            params={"access_token": token, "type": "image"},
            files={"media": f},
            timeout=60,
        )
    return _check(r.json())["media_id"]


def upload_img(path):
    """正文图（uploadimg）→ mmbiz url，不占素材库配额。"""
    token = get_token()
    with open(path, "rb") as f:
        r = requests.post(
            f"{API}/media/uploadimg",
            params={"access_token": token},
            files={"media": f},
            timeout=60,
        )
    return _check(r.json())["url"]


def create_draft(json_path):
    token = get_token()
    with open(json_path, encoding="utf-8") as f:
        payload = json.load(f)
    # 微信要原始 UTF-8 JSON，自己编码避免中文被转义出问题
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    r = requests.post(
        f"{API}/draft/add",
        params={"access_token": token},
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        timeout=60,
    )
    return _check(r.json())["media_id"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "myip":
        myip()
    elif cmd == "token":
        print(get_token())
    elif cmd == "upload_thumb":
        print(upload_thumb(sys.argv[2]))
    elif cmd == "upload_img":
        print(upload_img(sys.argv[2]))
    elif cmd == "create_draft":
        mid = create_draft(sys.argv[2])
        print(mid)
        print(
            "✅ 草稿已建，回 mp.weixin.qq.com → 草稿箱 → 找到这篇 → 点「发表」",
            file=sys.stderr,
        )
    else:
        sys.exit(f"未知子命令：{cmd}\n{__doc__}")


if __name__ == "__main__":
    main()
