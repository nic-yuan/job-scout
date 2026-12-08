# -*- coding: utf-8 -*-
"""阿里原始数据分类 + 腾讯/网易补充采集。产物：outputs/multi-<date>.md 与 data/jobs-multi-<date>.json"""
import datetime, json, os, re, sys, time
import urllib.error, urllib.request, http.cookiejar

sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()

# 目标品类（画像 categories.allow 的关键词化）
TIER1 = re.compile(r"生鲜|食品|蔬果|水果|冻品|水产|肉|粮油|餐饮|团餐|商超|超市|便利|即时零售|前置仓|社区团购|短保|烘焙|茶饮|乳品|农业|农产品|产地|基地采购|品类运营")
# 邻接：是采购/供应链，但不是生鲜食品
TIER2_OK = re.compile(r"采购|采销|供应链|品类|选品|招商")
# 排除：间接采购 / 工程 / 技术
EXCL = re.compile(r"市场采购|IT品类|IT采购|广告|媒体|IP品类|办公|行政|人力|HR|财务|法务|基建|工程|装修|车辆|研发|工程师|开发|算法|架构|测试|设计")

DEG = {"bachelor": "本科", "master": "硕士", "doctor": "博士", "college": "大专", None: "—"}


def alibaba():
    p = os.path.join(ROOT, "data", "raw", f"alibaba-{TODAY}.json")
    d = json.load(open(p, encoding="utf-8"))
    t1, t2 = [], []
    for it in d["items"]:
        nm = it.get("name") or ""
        jd = (it.get("description") or "") + (it.get("requirement") or "")
        locs = "/".join(it.get("workLocations") or [])
        if "杭州" not in locs:
            continue
        if not TIER2_OK.search(nm) or EXCL.search(nm.split("-")[-1]):
            continue
        exp = it.get("experience") or {}
        pub = datetime.datetime.fromtimestamp(it["publishTime"] / 1000).strftime("%Y-%m-%d") if it.get("publishTime") else ""
        rec = {
            "id": str(it.get("id")), "src": "阿里",
            "co": "阿里巴巴（" + (nm.split("-")[0] if "-" in nm else "集团") + "）",
            "ti": nm, "city": locs, "sal": "面议", "se": f"{exp.get('from') or ''}-{exp.get('to') or '不限'}年",
            "edu": DEG.get(it.get("degree"), str(it.get("degree"))), "publish": pub,
            "tags": it.get("tags") or [], "url": "https://talent.alibaba.com" + (it.get("positionUrl") or ""),
            "jd": jd.strip(),
        }
        (t1 if TIER1.search(nm) else t2).append(rec)
    return t1, t2


# ---------- 腾讯 ----------
TENCENT = ["采购", "供应链", "生鲜", "品类运营"]

def tencent():
    out, seen = [], set()
    for kw in TENCENT:
        for page in (1, 2, 3):
            url = ("https://careers.tencent.com/tencentcareer/api/post/Query?timestamp=%d"
                   "&countryId=&cityId=&bgIds=&productId=&categoryId=&parentCategoryId=&attrId="
                   "&keyword=%s&pageIndex=%d&pageSize=10&language=zh-cn&area=cn") % (
                int(time.time() * 1000), urllib.parse.quote(kw), page)
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
                    d = json.loads(r.read().decode("utf-8", "replace"))
            except Exception as e:
                print(f"  腾讯 {kw} p{page} 失败 {e!r}")
                break
            posts = (d.get("Data") or {}).get("Posts") or []
            for it in posts:
                pid = it.get("PostId")
                if pid in seen:
                    continue
                seen.add(pid)
                out.append({
                    "id": pid, "src": "腾讯", "co": "腾讯（" + (it.get("BGName") or "") + "）",
                    "ti": it.get("RecruitPostName") or "", "city": it.get("LocationName") or "",
                    "sal": "面议", "se": it.get("RequireWorkYearsName") or "", "edu": "—",
                    "publish": (it.get("LastUpdateTime") or "").replace("年", "-").replace("月", "-").replace("日", ""),
                    "tags": [], "url": it.get("PostURL") or "",
                    "jd": ((it.get("Responsibility") or "") + "\n" + (it.get("Requirement") or "")).strip(),
                })
            if len(posts) < 10:
                break
            time.sleep(0.3)
    return out


# ---------- 网易 ----------
def netease():
    for path, body in (
        ("/api/hr163/position/queryPage", {"pageNum": 1, "pageSize": 20, "keyword": "采购"}),
        ("/api/hr163/position/queryPage", {"pageNum": 1, "pageSize": 20, "keyword": "", "positionName": "采购"}),
    ):
        data = json.dumps(body).encode()
        req = urllib.request.Request("https://hr.163.com" + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": UA,
                                              "Referer": "https://hr.163.com/", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read().decode("utf-8", "replace")[:300]
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8", "replace")[:200]
        except Exception as e:
            return -1, repr(e)
    return -1, "no attempt"


def md_table(f, rows, empty="—"):
    if not rows:
        f.write(f"\n（无 {empty}）\n")
        return
    f.write("\n| # | 公司 | 岗位 | 城市 | 年限 | 学历 | 发布 | 链接 |\n|---|---|---|---|---|---|---|---|\n")
    for i, r in enumerate(rows, 1):
        f.write(f"| {i} | {r['co']} | {r['ti']} | {r['city']} | {r['se'] or '—'} | {r['edu']} | "
                f"{r['publish']} | [详情]({r['url']}) |\n")


def main():
    t1, t2 = alibaba()
    print(f"阿里：目标品类 {len(t1)} 条，邻接采购 {len(t2)} 条")
    tx = tencent()
    tx_hz = [x for x in tx if "杭州" in (x["city"] or "")]
    print(f"腾讯：{len(tx)} 条（杭州 {len(tx_hz)}）")
    code, txt = netease()
    print(f"网易 POST：{code} {txt[:160]}")

    out = {"generated_at": TODAY, "alibaba_target": t1, "alibaba_adjacent": t2,
           "tencent": tx, "netease_probe": {"http": code, "body": txt[:300]}}
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    jp = os.path.join(ROOT, "data", f"jobs-multi-{TODAY}.json")
    json.dump(out, open(jp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    os.makedirs(os.path.join(ROOT, "outputs"), exist_ok=True)
    mp = os.path.join(ROOT, "outputs", f"multi-{TODAY}.md")
    with open(mp, "w", encoding="utf-8") as f:
        f.write(f"# 大厂官方社招采集 · {TODAY}\n\n")
        f.write("来源全部是**官方社招接口/页面**，非平台代理。\n\n")
        f.write(f"- 阿里：全量扫描 4240 条社招 → 杭州 + 采购/供应链 {len(t1)+len(t2)} 条")
        f.write(f"（目标品类 {len(t1)}、邻接 {len(t2)}）\n")
        f.write(f"- 腾讯：关键词命中 {len(tx)} 条（杭州 {len(tx_hz)}）\n")
        f.write(f"- 网易：POST 探测 `{code}`\n\n")
        f.write("## 一、阿里 · 目标品类（生鲜/食品/供应链）\n")
        md_table(f, t1)
        f.write("\n## 二、阿里 · 邻接采购（非生鲜，供参考）\n")
        md_table(f, t2)
        f.write("\n## 三、腾讯（全部命中）\n")
        md_table(f, tx)
    print("→", mp)


if __name__ == "__main__":
    main()
