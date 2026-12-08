# job-scout

一个**先测转化、再谈覆盖**的求职工具：把岗位从多个来源收进来、按证据分级、按画像打分，再给出可投性分级与筛选结果。

> 本仓库是**产品层**（方法 + 脚本 + 原型），不含任何个人画像、简历、抓取结果或公司池。
> 个人数据放在本地 `data/`，通过 `.gitignore` 排除。

## 它解决什么问题

求职工具的通病是"抓了一堆岗位，却不知道投哪个、投了有没有回音"。本项目的取舍是：

- **证据分级**：L1（开过详情页，有 JD 原文）/ L2（只有列表字段）/ L3（只是线索），L2 以下不得评 A
- **可投性 A/B/C**：由门槛 severity 判定，`hard` 直接 C，不拿 B/C 凑数
- **排序**：先按可投性分层，层内按加权分；权重与平手规则来自画像
- **闭环**：台账记录投递与回音，同一批 30 投 0 回音即停量复盘

## 找岗方法：四条路线

| 路线 | 判据 | 拿到的证据 | 成本 |
|---|---|---|---|
| ① API | 接口返回 JSON 含岗位数组 | L1（常含 JD 全文） | 写一次，长期复用 |
| ② 快照 | 页面 DOM 里有渲染后的岗位 | L1（有链接） | 人工 1 分钟/屏 |
| ③ 索引 | 搜索引擎收录详情页 | L2 → 开详情升 L1 | 分钟级，滞后 1–5 周 |
| ④ 代理 | 岗位同步到招聘平台 | L1 | 低，但滞后、缺岗 |

排序逻辑：**API > 快照 > 索引 > 代理**。详见 `references/method-find-jobs.md`。

## 目录

```
references/     方法：找岗、筛选、打分、台账、指标、能力矩阵
assets/         公开事实与 schema：平台限制、入口注册表、画像 schema、示例画像
scripts/        可运行脚本：入口体检、快照解析、阿里/网易/腾讯采集、归档
prototype/      单页工作台（screen.html）：就地判分、排序、导入导出
```

## 快速开始

```bash
# 1. 这个入口能不能抓？先体检
python scripts/verify_entry.py https://zhaopin.meituan.com/web/social

# 2. 需要登录态的站：人工存页 → 解析
#    浏览器打开列表页 → Ctrl+S 存「仅 HTML」→ 放进 data/snapshots/ → 
python scripts/parse_snapshot.py

# 3. 阿里系全量（需先取 XSRF cookie，脚本内已处理）
python scripts/alibaba_harvest.py --city 杭州

# 4. 打开工作台判分
#    浏览器打开 prototype/screen.html
```

## 不包含什么

- 个人画像（`data/profile.json`）、简历与话术
- 抓取结果（`data/jobs-*.json`、`data/raw/`）
- 页面快照（`data/snapshots/`，可能含登录痕迹）
- 目标公司池（`assets/company-pool.json`）

想复现数据：按 `references/method-find-jobs.md` 自己跑一遍，或用 `assets/profiles/example-other-industry.json` 当画像自测。

## 证据与口径

数据真实性的口径是「链接有效 + 条数与页面自报一致 + JD 在返回体里」，**不含"仍在招"**——投递前必须重新打开确认。
已知限制与评审记录见 `references/capability-matrix.md` 与仓库 issue。

## 许可证

暂未指定开源许可证（默认保留所有权利）。如需对外复用，请先联系作者。
