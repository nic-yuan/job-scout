# -*- coding: utf-8 -*-
"""阿里系社招采集器（搜索结果即含完整 JD）。

用法：
    python alibaba_harvest.py                 # 默认：杭州 + 采购/供应链相关
    python alibaba_harvest.py --city 全国      # 不按城市过滤
产物：
    data/raw/alibaba-<date>.json    全量原始（含所有关键词命中）
    data/jobs-alibaba-<date>.json   归一化后的候选
    outputs/alibaba-<date>.md       人读清单
"""
import argparse, datetime, json, os, re, sys, time
import urllib.error, urllib.request, http.cookiejar

sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BASE = "https://talent.alibaba.com"
REF = BASE + "/off-campus/position-list?lang=zh"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYWORDS = ["采购", "供应链", "采销", "品类", "生鲜", "食品", "招商", "商品"]
REL_RE = re.compile(r"采购|供应链|采销|品类|招商|生鲜|食品|商品|供给|选品")
TECH_RE = re.compile(r"研发|工程师|开发|算法|架构|测试|设计|前端|后端|数据科学|SRE|运维")
CORE_RE = re.compile(r"采购|采销|供应链|品类|选品|招商")
DEGREE = {"bachelor": "本科", "master": "硕士", "doctor": "博士", "college": "大专", "none": "不限", None: "—"}
# 自动初判用的信号词（只是预分，最终以人工复核为准）
SIG = {
    "control": ["负责", "统筹", "搭建", "0-1", "从零", "负责业务", "对结果负责", "负责人", "独立"],
    "matching": ["GMV", "动销", "毛利", "损耗", "履约", "周转", "缺货", "门店", "商家", "供应商", "招商", "采销"],
    "ai": ["AI", "智能", "算法", "预测", "数据模型", "自动化"],
}
TODAY = datetime.date.today().isoformat()


def session():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    op.open(urllib.request.Request(REF, headers={"User-Agent": UA}), timeout=30).read()
    xsrf = next((c.value for c in cj if c.name == "XSRF-TOKEN"), "")
    if not xsrf:
        raise SystemExit("拿不到 XSRF-TOKEN")
    return op, xsrf


def post(op, xsrf, path, body, tries=3):
    h = {"Content-Type": "application/json;charset=UTF-8", "Accept": "application/json",
         "User-Agent": UA, "Referer": REF, "Origin": BASE, "X-XSRF-TOKEN": xsrf}
    data = json.dumps(body, ensure_ascii=False).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(BASE + path, data=data, headers=h, method="POST")
            with op.open(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 403 and i == 0:      # 令牌过期，重建会话
                op, xsrf = session()
                h["X-XSRF-TOKEN"] = xsrf
                continue
            raise
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))
    return {}


def score_dims(jd):
    out = {}
    for k, words in SIG.items():
        hit = sum(1 for w in words if w in jd)
        out[k] = min(5, hit)          # 粗略：命中几个信号给几分，上限 5
    out["category_fit"] = 0           # 品类留人工判
    return out


def norm(it):
    exp = it.get("experience") or {}
    ep = ""
    if exp.get("from") or exp.get("to"):
        ep = f"{exp.get('from') or ''}-{exp.get('to') or '不限'}年"
    ts = it.get("publishTime")
    pub = datetime.datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d") if ts else ""
    jd = (it.get("description") or "") + "\n" + (it.get("requirement") or "")
    return {
        "id": str(it.get("id")),
        "src": "阿里",
        "co": "阿里巴巴集团（" + (it.get("name", "").split("-")[0] if "-" in (it.get("name") or "") else "集团") + "）",
        "ti": it.get("name") or "",
        "city": "/".join(it.get("workLocations") or []),
        "sal": "面议（阿里不公开薪资）",
        "se": ep,
        "edu": DEGREE.get(it.get("degree"), str(it.get("degree"))),
        "url": BASE + (it.get("positionUrl") or ""),
        "publish": pub,
        "tags": it.get("tags") or [],
        "jd": jd.strip(),
        "d": score_dims(jd),
        "act": "",
        "gap": "",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="杭州")
    ap.add_argument("--pages", type=int, default=0, help="0=全量翻完")
    ap.add_argument("--page-size", type=int, default=50)
    a = ap.parse_args()

    op, xsrf = session()
    seen, rows, calls = {}, [], 0
    page, total = 1, None
    while True:
        if a.pages and page > a.pages:
            break
        try:
            r = post(op, xsrf, "/position/search", {
                "channel": "group_official_site", "keyword": "",
                "pageIndex": page, "pageSize": a.page_size, "language": "zh"})
        except Exception as e:
            print(f"  ! p{page} 失败 {e!r}")
            break
        calls += 1
        c = r.get("content") or {}
        ds = c.get("datas") or []
        total = c.get("totalCount") or total
        new = 0
        for it in ds:
            pid = str(it.get("id"))
            if pid in seen:
                continue
            seen[pid] = it
            nm = it.get("name") or ""
            locs = it.get("workLocations") or []
            city_ok = (a.city == "全国") or any(a.city in (x or "") for x in locs)
            if city_ok and REL_RE.search(nm) and not TECH_RE.search(nm) and CORE_RE.search(nm):
                rows.append(it)
            new += 1
        if page % 10 == 0 or new == 0:
            print(f"  p{page}: +{new}（累计 {len(seen)}/{total}，命中 {len(rows)}）")
        if not ds or new == 0 or (total and page * a.page_size >= total):
            break
        page += 1
        time.sleep(0.5)

    raw_dir = os.path.join(ROOT, "data", "raw")
    os.makedirs(raw_dir, exist_ok=True)
    raw_path = os.path.join(raw_dir, f"alibaba-{TODAY}.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"fetched_at": TODAY, "calls": calls, "total_scanned": len(seen),
                   "items": list(seen.values())}, f, ensure_ascii=False)

    jobs = [norm(x) for x in rows]
    jobs.sort(key=lambda j: j["publish"], reverse=True)
    jobs_path = os.path.join(ROOT, "data", f"jobs-alibaba-{TODAY}.json")
    with open(jobs_path, "w", encoding="utf-8") as f:
        json.dump({"generated_at": TODAY, "filter": {"city": a.city, "pages": a.pages},
                   "count": len(jobs), "jobs": jobs}, f, ensure_ascii=False, indent=1)

    out_dir = os.path.join(ROOT, "outputs")
    os.makedirs(out_dir, exist_ok=True)
    md_path = os.path.join(out_dir, f"alibaba-{TODAY}.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# 阿里系社招 · {TODAY}\n\n")
        f.write(f"- 扫描 {calls} 次请求，去重 {len(seen)} 条，命中「{a.city} + 采购/供应链相关」**{len(jobs)} 条**\n")
        f.write(f"- 原始：`{os.path.relpath(raw_path, ROOT)}`\n- 结构：`{os.path.relpath(jobs_path, ROOT)}`\n\n")
        f.write("| # | 岗位 | 城市 | 年限 | 学历 | 发布 | 标签 | 链接 |\n|---|---|---|---|---|---|---|---|\n")
        for i, j in enumerate(jobs, 1):
            f.write(f"| {i} | {j['ti']} | {j['city']} | {j['se'] or '—'} | {j['edu']} | {j['publish']} | "
                    f"{','.join(j['tags']) or '—'} | [详情]({j['url']}) |\n")
    print(f"\n== 完成：{len(jobs)} 条 → {md_path}")
    for j in jobs[:12]:
        print(f"  · {j['ti'][:46]:46s} | {j['city'][:8]:8s} | {j['publish']} | {','.join(j['tags'])}")


if __name__ == "__main__":
    main()
