# -*- coding: utf-8 -*-
"""存档：把 job-scout 打成带时间戳的 zip，并生成清单（含 sha256）。"""
import hashlib, json, os, sys, zipfile
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
ROOT = r"C:\Work\90-个人事务\求职\job-scout"
ts = datetime.now().strftime("%Y%m%d-%H%M")
out_dir = os.path.join(ROOT, "_archive")
os.makedirs(out_dir, exist_ok=True)
zip_path = os.path.join(out_dir, f"job-scout-{ts}.zip")

SKIP_DIRS = {"_archive", "__pycache__"}
SKIP_EXT = {".pyc"}

files = []
for cur, dirs, names in os.walk(ROOT):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for n in names:
        p = os.path.join(cur, n)
        if os.path.splitext(n)[1].lower() in SKIP_EXT:
            continue
        files.append(p)

manifest = {"archived_at": ts, "root": ROOT, "file_count": len(files), "files": []}
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(files):
        rel = os.path.relpath(p, ROOT)
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
        manifest["files"].append({"path": rel, "size": os.path.getsize(p), "sha256_16": h})
        z.write(p, rel)

mp = os.path.join(out_dir, f"manifest-{ts}.json")
json.dump(manifest, open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"归档 {len(files)} 个文件")
print(" zip     :", zip_path, f"({os.path.getsize(zip_path)/1024:.0f} KB)")
print(" manifest:", mp)
print("\n按目录统计：")
agg = {}
for f in manifest["files"]:
    top = f["path"].split(os.sep)[0] if os.sep in f["path"] else "(root)"
    agg[top] = agg.get(top, 0) + 1
for k, v in sorted(agg.items(), key=lambda x: -x[1]):
    print(f"   {k:14s} {v:3d} 个")
