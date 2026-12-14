# job-scout · 求职筛岗与投递闭环

> **在线浏览方法与能力**：<https://nic-yuan.github.io/job-scout/>
> 单页可读版：4 条找岗路线、证据分级、可投性判定、止损线与画像分离。

一个**先测转化、再谈覆盖**的求职工具：把岗位从多平台收进来、按证据分级、过硬门槛、按画像打分、给出可投性分级，再把「投了没投、回了没回」记成台账，用四个指标判断这套东西到底有没有用。

结构沿用 `contest-scout` 的两层切分：**产品（方法）** 与 **画像（个人）** 分开。

## 一、两层边界（最重要的约定）

| 层 | 定义 | 判断方法 | 目录 |
|---|---|---|---|
| **产品层** | 换一个人用也成立的方法、规则、字段、模板 | 把句子里的人名/城市/行业换掉，这句话还对不对？对 → 产品 | `references/` `assets/` |
| **画像层** | 只对你成立的身份、偏好、取舍、资源、话术 | 换个人就不成立 → 画像 | `data/` |
| **运行数据** | 台账、去重记录、日报 | 是使用产生的，不是规则 | `data/` `outputs/` |

一条红线：**产品层不得出现任何可识别个人的信息**（姓名、手机、公司名级的目标池、业绩数字、话术原文）。发布/分享时只发 `references/ assets/ scripts/`，`data/` 整个不出包。

> 对照：`contest-scout` 的公开仓库里还留着 `<your-name>` 与 `fit.mine`，就是这条线没守住的后果。本项目从第一天就按这条切。

## 二、目录

```
job-scout/
├── README.md                     ← 本文件（产品说明，可发布）
├── DECISIONS.md                  ← 决策记录（先抓还是先画像、采集器要不要合并）
├── SEPARATION-MAP.md             ← v2 旧文件 → 新位置 的逐段映射（证明没丢东西）
├── AUDIT.md                      ← 自审记录：查出什么、修了什么、还有什么没验证
├── 00-索引与回滚.md               ← 怎么用、怎么退回
├── references/                   ← 产品层：方法
│   ├── method-find-jobs.md        **找岗方法总纲**：四条路线、决策树、快照三步法
│   ├── intake.md                  采集方法：两种采集器、入口定档五步、落库三层
│   ├── profile-schema.md          画像字段说明（含脱敏清单）
│   ├── screening.md               筛选管线：门槛 → 白名单 → 详情页 → 去重 → 分级
│   ├── channels.md                三个平台的读法、限制、降级、停止条件
│   ├── bigtech-coverage.md        大厂社招入口核验与覆盖率（15 个入口，含阿里系 7 站）
│   ├── scoring.md                 四维打分框架、锚点、权重从哪来、平手规则
│   ├── pipeline.md                投递闭环：台账字段、跟进节奏、止损
│   ├── metrics.md                 四个指标的定义与算法
│   ├── output.md                  日报/周报/月报的结构要求
│   ├── prior-art.md               现成产品盘点：能借什么、不借什么
│   └── runbook.md                 每日执行手册（时间盒）
├── assets/                       ← 产品层：公开事实与 schema
│   ├── profiles/schema.json       画像 JSON Schema
│   ├── profiles/example-*.json    脱敏示例画像（给他人用 / 自测）
│   ├── sources.json               入口注册表：URL/参数/状态/验证日/证据
│   └── platforms.json             平台代码与限制（智联/猎聘/BOSS 的城市码、翻页限制）
├── prototype/                    ← 工具与视图（不依赖脚本，浏览器直接开）
│   ├── screen.html                工作台：采集模板 + 就地判分 + 排序 + 导入导出（localStorage）
│   └── rank.html                  只读排序快照（口径对照）
├── data/                         ← 个人层（不发布）
│   ├── profile.json               我的画像：身份、偏好、门槛、权重、目标池、话术
│   ├── ledger.csv                 投递台账（实例）
│   └── dedupe/                    去重记录与缺口声明
├── outputs/                      ← 每日清单、周报、月报（运行产出）
└── dist/                         ← 发布版：references + assets + scripts，无 data/
```

## 三、怎么跑一天

1. 读 `data/profile.json` 取画像 + `assets/platforms.json` 取渠道参数。
2. 按 `references/runbook.md` 的时间盒扫源、过硬门槛、开详情页、去重。
3. 按 `references/scoring.md` 打分，按 `references/screening.md` 定 A/B/C。
4. 出当日清单（结构见 `references/output.md`），A 级交给本人投递。
5. 投完写 `data/ledger.csv`，按 `references/pipeline.md` 排跟进。
6. 周一按 `references/metrics.md` 算四个数，只看北极星。

## 四、改东西改哪里

| 想改什么 | 改哪 |
|---|---|
| 换个行业/换个求职者 | 只改 `data/profile.json`，不动 `references/` |
| 平台改版、翻页限制变了 | `assets/platforms.json` + `references/channels.md` |
| 打分维度或锚点不合适 | `references/scoring.md`（框架）→ 权重仍由画像给 |
| 台账字段要加 | `references/pipeline.md` + `data/ledger.csv` 表头 + `schema` 无关 |
| 每日时长/配额 | `data/profile.json` 的 `capacity` / `quota` |
| 指标目标值 | `data/profile.json` 的 `metrics_targets` |

**一条纪律**：`references/` 里的规则若要引用个人事实，必须写成「从画像取某字段」，不能把事实写死。例：写「品类白名单见 profile.categories.allow」，不写「只做生鲜」。

## 五、发布前检查（三道）

1. `grep -ri "<你的姓名>\|<手机号>\|<公司池里的具体公司>\|<业绩数字>" references/ assets/` 必须为空。
2. `assets/profiles/` 里的示例必须是虚构或脱敏的，与原画像结构一致但值不同。
3. `data/` 不进 dist；`outputs/` 不进 dist（里面全是真实岗位与公司名）。

## 六、与 contest-scout 的对应

| contest-scout | job-scout |
|---|---|
| `data/profile.json`（现金偏好、门槛 severity、排序键） | `data/profile.json`（求职偏好、门槛 severity、权重与平手） |
| `assets/profiles/schema.json` + examples | 同 |
| `references/scoring.md` | `references/scoring.md` |
| `references/sources.md` / `source-strategy.md` | `references/channels.md` + `assets/platforms.json` |
| `references/verification.md`（证据分级） | `references/screening.md` 的 L1/L2/L3 |
| `references/output.md`（决策表 ≤10 行） | `references/output.md`（A 级 ≥3，清单 ≤10） |
| `scripts/` + `outputs/` | 暂缺（本会话 shell 不可用，见 `00-索引与回滚.md`） |

## scripts/（都已在本机跑通）

| 脚本 | 作用 |
|---|---|
| `verify_entry.py <URL>` | 入口体检：判 API / 快照 / POST / AUTH / SHELL，并给出下一步 |
| `parse_snapshot.py` | 快照解析：把人工 Ctrl+S 存下的页面变成标准岗位 JSON（已验证猎聘 30 条、美团 9 条） |
| `alibaba_harvest.py` | 阿里系全量采集（4240 条，XSRF 头 + 全量翻页） |
| `classify_and_more.py` | 阿里分类 + 腾讯/网易采集 |
| `merge_official.py` | 合并官方来源，出人读清单 |
| `probe_remaining.py` | 散点探测（历史记录用） |

## 数据口径与隐私规则（2026-12-03 评审后新增）

**口径**：data/ 下多个 JSON 是同一批岗位的不同视图，**不可按文件相加**。合并一律按 `(src, id)` 去重。
唯一数参考：阿里扫描 4240 / 杭州命中 128（目标 17）、网易 110（杭州 17）、腾讯 32（杭州 0）。

**隐私**：`data/snapshots/` 与 `outputs/` 含真实职位、公司、招聘人信息，且快照是**登录后页面**，可能夹带账号痕迹。
- 不进 `dist/`、不外发、不上传
- 归档只在本机（`_archive/*.zip` 含 sha256 清单）
- 待办：`scrub_snapshot.py` 脱敏后再考虑外传

**评审**：见 `REVIEW.md`（含 R1–R10 十条发现与修复状态）。归档：`_archive/job-scout-20261203-1631.zip`（210 文件）。
