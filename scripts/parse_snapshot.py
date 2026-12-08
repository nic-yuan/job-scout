# -*- coding: utf-8 -*-
"""快照解析器：把「人工登录后 Ctrl+S 存下来的页面」解析成标准岗位 JSON。

方法定位：不碰账号、不跑浏览器自动化，用于所有 SPA / 需登录态的招聘站
（美团、字节、BOSS、猎聘列表）。适用性判断见 references/method-snapshot.md。

用法：
    python parse_snapshot.py                      # 解析 data/snapshots/ 下所有 html
    python parse_snapshot.py 某个文件.html
产物：
    data/parsed-<platform>-<date>.json
    outputs/snapshot-<date>.md
"""
import datetime, glob, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAP = os.path.join(ROOT, "data", "snapshots")
TODAY = datetime.date.today().isoformat()
CITY_RE = re.compile(r"北京|上海|广州|深圳|杭州|南京|苏州|成都|武汉|合肥|西安|长沙|郑州|重庆|天津|宁波|嘉兴|湖州|绍兴|温州|厦门|福州|青岛|济南|无锡|常州|佛山|东莞|昆明|南昌|贵阳|石家庄|太原|沈阳|大连|哈尔滨|长春|兰州|乌鲁木齐|呼和浩特|海口|南宁|珠海|中山|惠州")


def read_html(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8", "gb18030"):
        try:
            return raw.decode(enc), enc
        except Exception:
            continue
    return raw.decode("utf-8", "replace"), "utf-8?"


def detect(html, name=""):
    if "zhaopin.meituan.com" in html or "position_list_item" in html:
        return "meituan"
    if "liepin.com" in html:
        return "liepin"
    if "jobs.bytedance.com" in html:
        return "bytedance"
    if "zhipin.com" in html:
        return "boss"
    if "zhaopin.com" in html:
        return "zhaopin"
    return "unknown"


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def parse_meituan(html):
    out = []
    for blk in re.split(r'class="position_list_item cursor_pointer"', html)[1:]:
        blk = blk[:4000]
        m = re.search(r'data-jobunionid="(\d+)"', blk)
        title = re.search(r'class="postion_name">.*?class="title[^"]*">([^<]+)<', blk, re.S)
        cities = re.findall(r'<span>([^<]*?(?:' + CITY_RE.pattern + r')[^<]*)</span>', blk)
        upd = re.search(r"更新于([\d/]+)", blk)
        dept = re.search(r'mtdicon-floor[^>]*></i><span>([^<]+)</span>', blk)
        duty = re.findall(r'class="desc[^"]*">([^<]+)<', blk)[:2]
        sal = re.search(r'(\d+(?:\.\d+)?-\d+(?:\.\d+)?k(?:·\d+薪)?)', blk)
        if not (m and title):
            continue
        out.append({
            "id": m.group(1), "src": "美团",
            "co": "美团（" + (clean(dept.group(1)) if dept else "") + "）",
            "ti": clean(title.group(1)),
            "city": "、".join(dict.fromkeys(c.strip() for c in cities)) if cities else "",
            "sal": sal.group(1) if sal else "", "se": "", "edu": "",
            "publish": (upd.group(1).replace("/", "-") if upd else ""),
            "url": "https://zhaopin.meituan.com/web/position/detail?jobUnionId=%s&highlightType=social" % m.group(1),
            "jd": clean(" ".join(duty)),
            "tags": [],
        })
    return out


def parse_liepin(html):
    out, seen = [], set()
    # 卡片块：以 jobDetailBox 为界
    for blk in re.split(r'jobDetailBox', html)[1:]:
        blk = blk[:2600]
        m = re.search(r'href="https://www\.liepin\.com/job/(\d+)\.shtml', blk)
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        title = re.search(r'target="_blank"[^>]*>([^<]{2,40})</a>', blk)
        if not title:
            title = re.search(r'title="([^"]{2,40})"', blk)
        sal = re.search(r'(\d+(?:\.\d+)?-\d+(?:\.\d+)?k(?:·\d+薪)?)', blk)
        cities = CITY_RE.findall(blk[:900])
        yrs = re.search(r'(\d+-\d+年|经验不限|\d+年以上)', blk[:900])
        edu = re.search(r'(本科|硕士|大专|博士|学历不限|中专/中技)', blk[:900])
        out.append({
            "id": m.group(1), "src": "猎聘",
            "co": "", "ti": re.sub(r"^招聘", "", clean(title.group(1))) if title else "",
            "city": "、".join(dict.fromkeys(cities[:2])),
            "sal": sal.group(1) if sal else "", "se": yrs.group(1) if yrs else "",
            "edu": edu.group(1) if edu else "", "publish": "",
            "url": "https://www.liepin.com/job/%s.shtml" % m.group(1),
            "jd": "", "tags": [],
        })
    return out


def parse_bytedance(html):
    """字节：<a data-id="<id>" href=".../position/<id>/detail"> 包裹卡片。"""
    out, seen = [], set()
    for blk in re.split(r'<a data-id="', html)[1:]:
        blk = blk[:2200]
        m = re.match(r'(\d{6,})"', blk)
        if not m or m.group(1) in seen:
            continue
        pid = m.group(1)
        seen.add(pid)
        title = re.search(r'positionItem-title-text">([^<]+)<', blk)
        if not title:
            continue
        sub = re.search(r'positionItem-subTitle">(.*?)</div>', blk, re.S)
        spans = re.findall(r"<span[^>]*>([^<]{1,30})</span>", sub.group(1)) if sub else []
        city = CITY_RE.search(" ".join(spans))
        kind = next((s for s in spans if s in ("正式", "实习", "兼职")), "")
        cat = re.search(r'infoText-category[^>]*>.*?clamp-content">([^<]+)<', blk, re.S)
        out.append({
            "id": pid, "src": "字节",
            "co": "字节跳动",
            "ti": clean(title.group(1)),
            "city": city.group(0) if city else "",
            "sal": "", "se": "", "edu": "",
            "publish": "",
            "url": "https://jobs.bytedance.com/experienced/position/%s/detail" % pid,
            "jd": "",
            "tags": [x for x in (kind, clean(cat.group(1)) if cat else "") if x],
        })
    return out


PARSERS = {"meituan": parse_meituan, "liepin": parse_liepin, "bytedance": parse_bytedance}

def main():
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(SNAP, "*.html")))
    if not files:
        print("没有找到 html 快照")
        return
    all_rows, report = [], []
    for p in files:
        html, enc = read_html(p)
        plat = detect(html, os.path.basename(p))
        fn = PARSERS.get(plat)
        rows = fn(html) if fn else []
        print(f"\n{os.path.basename(p)[:52]} | {plat} | {len(html)} chars | 解析 {len(rows)} 条")
        for r in rows[:5]:
            print(f"   · {r['ti'][:30]:30s} | {r['city'][:14]:14s} | {r['sal'] or '—':12s} | {r['publish'] or '—'}")
        report.append((plat, len(rows), os.path.basename(p)))
        all_rows.extend(rows)

    # 去重
    seen, uniq = set(), []
    for r in all_rows:
        k = (r["src"], r["id"])
        if k in seen:
            continue
        seen.add(k); uniq.append(r)

    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    jp = os.path.join(ROOT, "data", f"parsed-snapshot-{TODAY}.json")
    json.dump({"generated_at": TODAY, "count": len(uniq), "jobs": uniq},
              open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    mp = os.path.join(ROOT, "outputs", f"snapshot-{TODAY}.md")
    with open(mp, "w", encoding="utf-8") as f:
        f.write(f"# 快照解析结果 · {TODAY}\n\n来源为人工保存的页面（非接口），共 {len(uniq)} 条。\n\n")
        f.write("| 平台 | 条数 | 文件 |\n|---|---|---|\n")
        for plat, n, name in report:
            f.write(f"| {plat} | {n} | {name} |\n")
        f.write("\n| # | 来源 | 岗位 | 城市 | 薪资 | 年限 | 学历 | 发布 | 链接 |\n|---|---|---|---|---|---|---|---|---|\n")
        for i, r in enumerate(uniq, 1):
            f.write(f"| {i} | {r['src']} | {r['ti']} | {r['city']} | {r['sal'] or '—'} | {r['se'] or '—'} | "
                    f"{r['edu'] or '—'} | {r['publish'] or '—'} | [详情]({r['url']}) |\n")
    print(f"\n合计 {len(uniq)} 条 → {jp}")
    print("→", mp)


if __name__ == "__main__":
    main()
