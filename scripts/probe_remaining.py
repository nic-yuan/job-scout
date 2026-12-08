# -*- coding: utf-8 -*-
"""剩余大厂接口穷举探测：字节/美团/京东/拼多多/快手/小红书/蚂蚁/滴滴。"""
import json, sys, urllib.error, urllib.parse, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
Q = urllib.parse.quote("采购")


def hit(tag, url, method="GET", body=None, ref=None, extra=None):
    h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
         "Accept-Language": "zh-CN,zh;q=0.9"}
    if ref:
        h["Referer"] = ref
        p = urllib.parse.urlparse(ref)
        h["Origin"] = p.scheme + "://" + p.netloc
    if extra:
        h.update(extra)
    data = None
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode()
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            txt = r.read().decode("utf-8", "replace")
            jsonish = txt.lstrip().startswith(("{", "["))
            print(f"  [{tag}] {r.status} {'JSON' if jsonish else 'HTML'} len={len(txt)} :: {txt[:130].replace(chr(10),' ')}")
            return r.status, txt
    except urllib.error.HTTPError as e:
        t = e.read().decode("utf-8", "replace")
        print(f"  [{tag}] {e.code} :: {t[:110].replace(chr(10),' ')}")
    except Exception as e:
        print(f"  [{tag}] ERR {e!r}"[:130])
    return -1, ""


print("== 字节")
for path in ["/api/v1/search/job/posts", "/api/v1/search/job/posts/v2", "/api/v1/job/posts"]:
    for m in ("POST", "GET"):
        url = "https://jobs.bytedance.com" + path + (f"?keyword={Q}&limit=10&offset=0&portal_type=6" if m == "GET" else "")
        hit(f"{m} {path}", url, m, {"keyword": "采购", "limit": 10, "offset": 0, "portal_type": 6} if m == "POST" else None,
            "https://jobs.bytedance.com/experienced/position")
hit("GET atsx", "https://atsx.bytedance.com/api/v1/search/job/posts?keyword=%s&limit=10" % Q)

print("== 美团")
for path in ["/api/recruit/job/search", "/api/recruit/job/list", "/api/official/job/list",
             "/api/official/job/search", "/api/job/search", "/api/position/search"]:
    for m in ("POST", "GET"):
        url = "https://zhaopin.meituan.com" + path + (f"?keyword={Q}&pageNo=1&pageSize=10" if m == "GET" else "")
        hit(f"{m} {path}", url, m,
            {"keyword": "采购", "pageNo": 1, "pageSize": 10, "jobFamilyIdList": [], "cityIdList": []} if m == "POST" else None,
            "https://zhaopin.meituan.com/web/social")

print("== 京东")
for path in ["/web/job/job_info_list/3", "/api/job/search", "/api/job/job_info_list",
             "/web/api/job/list", "/api/position/search"]:
    hit("GET " + path, "https://zhaopin.jd.com" + path + f"?keyword={Q}",
        ref="https://zhaopin.jd.com/web/job/job_info_list/3")

print("== 拼多多")
for host in ["https://careers.pddglobalhr.com", "https://careers.pinduoduo.com"]:
    for path in ["/api/careers/post/list", "/api/careers/position/list", "/api/v1/position/list", "/api/position/list"]:
        hit("GET " + host[-24:] + path, host + path + f"?keyword={Q}&page=1&pageSize=10",
            ref=host + "/", extra={"Content-Type": "application/json"})

print("== 快手")
for path in ["/recruit/e/api/v1/position/list", "/api/v1/position/list", "/recruit/api/v1/position/list"]:
    hit("GET " + path, "https://zhaopin.kuaishou.cn" + path + f"?keyword={Q}&page=1&pageSize=10",
        ref="https://zhaopin.kuaishou.cn/")

print("== 小红书")
for path in ["/api/position/list", "/api/position/search", "/api/v1/position/list", "/api/job/list"]:
    for m in ("GET", "POST"):
        url = "https://job.xiaohongshu.com" + path + (f"?keyword={Q}&page=1&pageSize=10" if m == "GET" else "")
        hit(f"{m} {path}", url, m, {"keyword": "采购", "page": 1, "pageSize": 10} if m == "POST" else None,
            "https://job.xiaohongshu.com/")

print("== 蚂蚁")
for path in ["/position/search", "/api/position/search", "/api/v1/position/search"]:
    hit("POST " + path, "https://talent.antgroup.com" + path, "POST",
        {"channel": "group_official_site", "keyword": "", "pageIndex": 1, "pageSize": 10, "language": "zh"},
        "https://talent.antgroup.com/")

print("== 滴滴")
for path in ["/api/position/list", "/api/v1/position/list", "/api/job/list", "/position/list"]:
    hit("GET " + path, "https://talent.didiglobal.com" + path + f"?keyword={Q}&page=1&pageSize=10",
        ref="https://talent.didiglobal.com/")
