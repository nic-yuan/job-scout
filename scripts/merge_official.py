# -*- coding: utf-8 -*-
"""合并官方社招采集结果 → outputs/official-<date>.md"""
import datetime, json, os, re, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()

TIER1 = re.compile(r"生鲜|食品|蔬果|水果|冻品|水产|肉|粮油|餐饮|团餐|商超|超市|便利|即时零售|前置仓|社区团购|短保|烘焙|茶饮|乳品|农业|农产品|产地|基地采购|品类运营")
BUY = re.compile(r"采购|采销|供应链|品类|选品|招商")
EXCL = re.compile(r"市场采购|IT品类|IT采购|广告|媒体|IP品类|办公|行政|人力|财务|法务|基建|工程|装修|车辆|研发|工程师|开发|算法|架构|测试|设计")

multi = json.load(open(os.path.join(ROOT, "data", f"jobs-multi-{TODAY}.json"), encoding="utf-8"))
ne = json.load(open(os.path.join(ROOT, "data", "raw", f"netease-{TODAY}.json"), encoding="utf-8"))

ali_t1 = multi["alibaba_target"]
ali_t2 = multi["alibaba_adjacent"]
tx = multi["tencent"]

ne_rows = []
for it in ne["items"]:
    nm = it.get("name") or ""
    place = ",".join(it.get("workPlaceNameList") or [])
    if "杭州" not in place:
        continue
    if not BUY.search(nm):
        continue
    ts = it.get("updateTime")
    pub = datetime.datetime.fromtimestamp(int(ts) / 1000).strftime("%Y-%m-%d") if ts else ""
    ne_rows.append({
        "id": str(it.get("id")), "src": "网易",
        "co": "网易（" + (it.get("firstDepName") or "") + "）", "ti": nm, "city": place,
        "sal": "面议", "se": it.get("reqWorkYearsName") or "", "edu": it.get("reqEducationName") or "",
        "publish": pub, "tags": [],
        "url": "https://hr.163.com/position/detail.html?id=" + str(it.get("id")),
        "jd": ((it.get("description") or "") + "\n" + (it.get("requirement") or "")).strip(),
    })
ne_t1 = [r for r in ne_rows if TIER1.search(r["ti"])]
ne_t2 = [r for r in ne_rows if not TIER1.search(r["ti"])]

def table(f, rows):
    if not rows:
        f.write("\n（无）\n"); return
    f.write("\n| # | 公司 | 岗位 | 城市 | 年限 | 学历 | 发布 | 链接 |\n|---|---|---|---|---|---|---|---|\n")
    for i, r in enumerate(rows, 1):
        f.write(f"| {i} | {r['co']} | {r['ti']} | {r['city']} | {r['se'] or '—'} | {r['edu']} | "
                f"{r['publish']} | [详情]({r['url']}) |\n")

mp = os.path.join(ROOT, "outputs", f"official-{TODAY}.md")
with open(mp, "w", encoding="utf-8") as f:
    f.write(f"# 大厂官方社招采集 · {TODAY}\n\n")
    f.write("全部来自**官方社招接口**（非平台代理），JD 为接口原文。\n\n")
    f.write("| 来源 | 扫描量 | 杭州命中 | 说明 |\n|---|---|---|---|\n")
    f.write(f"| 阿里（集团+7 BU） | 4240（全量翻完） | {len(ali_t1)+len(ali_t2)} | 目标品类 {len(ali_t1)} / 邻接采购 {len(ali_t2)} |\n")
    f.write(f"| 腾讯 | 32 | {len([x for x in tx if '杭州' in (x['city'] or '')])} | 杭州无采购类命中 |\n")
    f.write(f"| 网易 | 110（去重） | {len(ne_rows)} | 目标品类 {len(ne_t1)} / 邻接 {len(ne_t2)} |\n\n")
    f.write("## 一、阿里 · 目标品类（生鲜 / 食品 / 供应链）\n"); table(f, ali_t1)
    f.write("\n## 二、网易 · 目标品类\n"); table(f, ne_t1)
    f.write("\n## 三、阿里 · 邻接采购（非生鲜，供参考）\n"); table(f, ali_t2)
    f.write("\n## 四、网易 · 邻接采购\n"); table(f, ne_t2)
    f.write("\n## 五、腾讯（全部命中，含外地）\n"); table(f, tx)

allj = {"generated_at": TODAY, "alibaba_target": ali_t1, "alibaba_adjacent": ali_t2,
        "netease_target": ne_t1, "netease_adjacent": ne_t2, "tencent": tx}
json.dump(allj, open(os.path.join(ROOT, "data", f"jobs-official-{TODAY}.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(f"阿里目标 {len(ali_t1)} / 阿里邻接 {len(ali_t2)} / 网易目标 {len(ne_t1)} / 网易邻接 {len(ne_t2)} / 腾讯 {len(tx)}")
print("→", mp)
for r in ali_t1[:10]:
    print(f"  · {r['ti'][:52]:52s} | {r['city'][:6]:6s} | {r['publish']}")
