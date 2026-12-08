# 现成产品盘点（产品层）

> 2026-12-03 检索。结论先行：**没有"中文求职 + 画像匹配 + 台账闭环"的完整开源产品**，只有可拼装的零件。
> 星标与更新时间以仓库当时的页面为准，此处只作方向判断，不引用具体数字作决策依据。

## 一、抓取类

| 项目 | 覆盖 | 能借什么 | 不能借 / 注意 |
|---|---|---|---|
| [speedyapply/JobSpy](https://github.com/speedyapply/JobSpy) | LinkedIn / Indeed / Glassdoor / ZipRecruiter / Bayt / Naukri / BDJobs / Google | 统一 `scrape_jobs()` 接口、DataFrame 输出、代理与限速处理、多 country 参数 | **不含中国平台**；架构可抄，源要重写 |
| [JobFunnel](https://github.com/Arax1/JobFunnel) | Indeed / LinkedIn 等（老牌） | **master CSV + 每条 `status` 列**的台账式设计；scrape → filter → review 三段式 | 源同样非中国；`status` 枚举比我们的粗 |
| [xixiluo95/zhaopin](https://github.com/xixiluo95/zhaopin) | BOSS + 51job + 智联，多城市多关键词，列表+详情 | **"大页列表 + 小批详情"交替的 V2 缓冲策略**，正是规避风控的关键手法；Chrome 扩展辅助 | 个人项目，维护不保证；直接跑要自己承担风控后果 |
| [LiShui666/boss_jobs_spider](https://github.com/LiShui666/boss_jobs_spider) | BOSS（2026 新版） | DrissionPage 伪装指纹取 cookie → 走 API 取列表与详情；数据清洗 + 词云 | 强依赖 BOSS 当前接口形状，易碎 |
| [BetaZhang/zhipin-crawler](https://github.com/BetaZhang/zhipin-crawler) | BOSS | Puppeteer 方案，配置化的搜索关键字/薪资/经验筛选 | 2025-06 标注可用，时间较旧 |

## 二、匹配 / 关键词类

| 项目 | 能借什么 | 与我们的关系 |
|---|---|---|
| [srbhr/Resume-Matcher](https://github.com/srbhr/Resume-Matcher) | 简历 × JD 的关键词抽取与 ATS 打分；支持本地 Ollama；`JD Match` 会标出关键词落在哪 | **正好补上"关键词从哪来"这一环**：从简历与一批 JD 双向抽词，比人拍脑袋列词表靠谱 |
| 商业产品（Jobscan 类） | 关键词匹配、ATS 通过率提示 | 思路可参考，数据不出本地更合适 |

## 三、结论：抄架构，不抄代码

能直接复用的只有三样：

1. **JobFunnel 的台账形状**：master CSV + `status` 列 —— 我们 `pipeline.md` 的 16 字段是它的加强版。
2. **xixiluo95 的缓冲策略**：大页拉列表、小批取详情、交替进行 —— 写进 `intake.md` 的限速与礼让。
3. **Resume-Matcher 的关键词抽取**：解决"词表从哪来"，且能本地跑。

不能直接复用的原因：

- 全是**抓取库**，没有"证据分级 / 门槛 severity / 可投性 A-B-C / 止损线"这些**判断层**——而这层才是本项目的差异点，也是上一版失败的教训所在。
- 没有一个做"画像与产品分离"。这意味着它们都无法回答"换一个人用会怎样"。
- 合规上：这些仓库绕的是同一批风控，直接 fork 上线等于替别人承担封号风险。**只借思路，登录态与账号自己负责，且只做自用。**

## 四、拼装路线（如果只借不写）

```
JobSpy 的接口形状（scrape_jobs → DataFrame）
  + xixiluo95 的缓冲节奏（列表大页 / 详情小批）
  + Resume-Matcher 的关键词抽取（简历 × JD）
  + 我们的 references/screening.md（门槛 → 可投性）
  + 我们的 references/pipeline.md（台账 → 止损）
```

前三个是"能不能拿到数据"，后两个是"拿到之后有没有用"。**缺后两个的项目都会停在"抓了一堆岗位"这一步**——这也解释了为什么 GitHub 上抓取项目多、决策项目少。
