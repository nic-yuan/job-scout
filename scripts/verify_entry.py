# -*- coding: utf-8 -*-
"""入口体检器：给一个招聘页 URL，判定它该走哪条采集路线。

判定等级（按可靠性从高到低）：
    API      接口直接返回岗位数据（最优，可批量分页）
    SNAPSHOT 页面含渲染后的岗位 DOM（可人工存页 + parse_snapshot.py 解析）
    POST     接口存在但需要换方法/参数
    AUTH     需要登录态或授权令牌
    BLOCKED  风控（验证码/签名）
    SHELL    纯 SPA 空壳，既无数据也无 API 线索

用法：
    python verify_entry.py https://zhaopin.meituan.com/web/social
    python verify_entry.py https://talent.alibaba.com/off-campus/position-detail?positionId=100051960001
"""
import json, re, sys, urllib.error, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

JOB_MARKS = [
    ("jobUnionId", r"jobUnionId=\d+"),
    ("猎聘岗位链接", r"/job/\d+\.shtml"),
    ("智联岗位编号", r"J\d{8,}"),
    ("BOSS 岗位", r"job_detail/\w+\.html"),
    ("岗位卡片类名", r"position_list_item|job-card-wrapper|job-list-item"),
    ("JSON 岗位数组", r'"(?:jobList|positionList|datas|posts)"\s*:\s*\['),
    ("JD 正文", r"职位描述|岗位职责|任职要求"),
]


def fetch(url, method="GET", body=None):
    h = {"User-Agent": UA, "Accept": "text/html,application/json,*/*", "Accept-Language": "zh-CN,zh;q=0.9"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=25) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(3_000_000)
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read(20_000)
    except Exception as e:
        return -1, repr(e), b""


def classify(url):
    st, ctype, raw = fetch(url)
    txt = raw.decode("utf-8", "replace")
    print(f"\n=== {url[:96]}")
    print(f"    HTTP {st} | {ctype or '-'} | {len(txt)} chars")
    if st == -1:
        print("    → BLOCKED/网络异常：", ctype)
        return "BLOCKED"
    if st == 405:
        print("    → POST：路径存在但只吃 POST（换方法再试）")
        return "POST"
    if st in (401, 403):
        snippet = txt[:120].replace("\n", " ")
        print(f"    → AUTH/BLOCKED：{snippet}")
        return "AUTH"
    if st == 404:
        print("    → SHELL：404（路径错，别当封禁）")
        return "SHELL"

    if txt.lstrip().startswith(("{", "[")):
        try:
            d = json.loads(txt)
        except Exception:
            d = None
        # 递归找"最大的、看起来像岗位数组"的列表
        best = []

        def walk(node, depth=0):
            nonlocal best
            if depth > 6:
                return
            if isinstance(node, list):
                dicts = [x for x in node if isinstance(x, dict)]
                if len(dicts) >= 2 and len(dicts) > len(best):
                    keys = {k.lower() for k in dicts[0]}
                    if keys & {"name", "title", "postname", "positionname", "recruitpostname",
                               "jobname", "id", "postid", "positionid"}:
                        best = dicts
                for x in node:
                    walk(x, depth + 1)
            elif isinstance(node, dict):
                for v in node.values():
                    walk(v, depth + 1)

        walk(d)
        if best:
            print(f"    JSON 岗位数组: {len(best)} 条 | 首条字段: {list(best[0])[:12]}")
            print("    → API：可直接批量采集 ✅")
            return "API"
        # 有 total 但无列表，可能是参数不对
        flat = txt[:4000]
        for k in ("count", "totalCount", "total", "numTotal"):
            m = re.search(r'"%s"\s*:\s*(\d+)' % k, flat)
            if m:
                print(f"    JSON 含 {k}={m.group(1)} 但无岗位数组（参数不对）")
                break
        print("    → SHELL：JSON 但无岗位列表（可能需要参数）")
        return "SHELL"

    title = re.search(r"<title[^>]*>([^<]*)</title>", txt, re.I)
    body_len = len(re.sub(r"<[^>]+>", "", txt))
    print(f"    title: {(title.group(1).strip() if title else '')[:40]} | 去标签正文 {body_len} 字符")

    hits = []
    for name, pat in JOB_MARKS:
        c = len(re.findall(pat, txt))
        if c:
            hits.append((name, c))
    if hits:
        print("    岗位标记:", ", ".join(f"{k}×{v}" for k, v in hits))
        strong = any(k in ("jobUnionId", "猎聘岗位链接", "BOSS 岗位", "JSON 岗位数组") for k, _ in hits)
        print("    → " + ("SNAPSHOT：页面已渲染岗位，可『人工存页 + parse_snapshot.py』✅"
                         if strong else "SNAPSHOT(弱)：疑似卡片，存页后试解析"))
        return "SNAPSHOT"

    if body_len < 1200:
        print("    → SHELL：纯 SPA 空壳（无数据、无接口线索）")
    else:
        print("    → SHELL/UNKNOWN：有内容但无岗位标记（可能是详情页壳或风控页）")
    return "SHELL"


if __name__ == "__main__":
    urls = sys.argv[1:]
    if not urls:
        urls = [
            "https://careers.tencent.com/tencentcareer/api/post/Query?keyword=%E9%87%87%E8%B4%AD&pageIndex=1&pageSize=5&language=zh-cn&area=cn",
            "https://m.zhaopin.com/jobs/CC383625320J40675878909.htm",
            "https://www.liepin.com/job/1986856399.shtml",
            "https://zhaopin.meituan.com/web/social",
            "https://jobs.bytedance.com/experienced/position",
            "https://talent.alibaba.com/off-campus/position-detail?positionId=100051960001",
        ]
    for u in urls:
        classify(u)
