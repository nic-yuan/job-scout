# 画像 schema 说明（产品层）

> 对应文件：`assets/profiles/schema.json`（校验用）、`assets/profiles/example-*.json`（示例）、`data/profile.json`（我的实例）
> 原则：**schema 是产品的，值是画像的。** 这里只定义"有哪些位置"，不定义"填什么"。

## 一、设计思路

画像只回答四件事：

1. **我是谁**（identity）——决定哪些门槛我根本过不了。
2. **我要什么**（objective / tracks / categories）——决定排序方向。
3. **我有什么**（assets：履历、业绩数字、作品、内推关系）——决定哪些门槛能自证。
4. **我不能接受什么**（constraints / prohibitions）——硬边界，不可被"高薪"或"机会难得"豁免。

打分权重、指标目标、每日配额、时间预算都属于**偏好**，放 `preferences` / `capacity` / `metrics_targets`，不放 `references/`——因为换个人就不同。

## 二、字段表

| 字段 | 类型 | 说明 | 敏感 |
|---|---|---|---|
| `version` | int | schema 版本，常量 1 | 否 |
| `updated_at` / `updated_by` | string | 最后修改日 / 改了什么 | 否 |
| `identity.name` | string | 姓名 | **是** |
| `identity.location` / `home_base` | string | 常驻地、通勤中心 | **是** |
| `identity.contact` | object | 手机、邮箱、平台账号 | **是** |
| `identity.career_years` / `gap_years` | number | 从业年数、空窗年数 | 是 |
| `identity.education` / `certificates` | array | 学历、证书（如 某职业资格证） | 是 |
| `identity.resume_variants` | array | 简历版本（A/B 版指向的文件） | **是** |
| `objective.primary` | enum | `land_fast`（先上岸）/ `quality`（宁缺毋滥）/ `salary` | 否 |
| `objective.note` | string | 一句话说明，写清为什么 | 否 |
| `tracks[]` | array | 每条线：`id` / `name` / `share` / `must` | 否 |
| `categories.allow` / `deny` | array | 品类白名单 / 黑名单（按采购对象，不按公司行业） | 是 |
| `gates[]` | array | 门槛清单，见下节 | 是 |
| `weights` | object | 打分维度权重，合计 100 | 否 |
| `tie_break` | array | 同分时的比较顺序 | 否 |
| `actionability_rules` | object | 是否覆盖产品默认的 A/B/C 判定阈值 | 否 |
| `capacity` | object | 每周可投入小时、每日时间盒、单轮详情页上限 | 否 |
| `quota` | object | 每轮推送上限、A 级下限、投递时限、是否"没投完不开下一轮" | 否 |
| `geo` | object | 要跑的城市/县、轮换表、是否设城市门槛 | 是 |
| `keywords` | object | 必跑词、行业词、地名组合规则 | 是 |
| `company_pool` | array | 目标公司池（定向扫描用） | **是** |
| `assets.quantified` | array | 可回灌的业绩数字（简历与话术共用） | **是** |
| `assets.scripts` | array | 卡点 → 话术（一句话版 / 30 秒版） | **是** |
| `assets.referrals` | array | 内推关系（前同事、前客户） | **是** |
| `metrics_targets` | object | 四个指标的目标值 | 否 |
| `stop_loss` | object | 止损触发条件与动作 | 否 |
| `prohibitions` | array | 不可逾越的红线（不造假、不代投等） | 否 |
| `assumptions` | array | 当前口径依赖的假设，变了要复核 | 否 |

## 三、`gates[]` 的结构与严重度

这是整个工具最关键的一段。**门槛不是"要求高不高"，而是"我能不能自证、化解要多少成本"。**

```json
{
  "id": "ka_headquarters",
  "label": "全国性 KA 总部级客户操盘",
  "severity": "hard",
  "why": "JD 要求自带 KA 资源，我的履历无法自证",
  "cost": null,
  "evidence_that_would_flip": "有 1 个全国连锁客户的年度合同案例"
}
```

| severity | 含义 | 对可投性的影响 |
|---|---|---|
| `hard` | 无法由真实履历自证，也无法叙事化解 | 命中即 **C**，只列示不投 |
| `convertible` | 有差距但能被已有证据/叙事化解（空窗、年限偏紧、品类不专、职级高） | 命中进 **B**；若画像里有对应话术且能自证 → 可判 **A** |
| `unknown` | 没有依据判断，需要详情页或对方确认 | 不进 A，等核实后重判 |
| `none` | 明确无此要求 | 不拦截 |

`cost` 用小时数表示化解成本（沿用 contest-scout 的 `cost_hours` 思路），没有成本就写 `null`，不要写 0 假装免费。

## 四、哪些字段绝不出现在产品层

发布/分享前逐项检查，任何一条出现在 `references/` 或 `assets/` 里都算缺陷：

- 姓名、手机号、邮箱、平台账号
- 城市与常驻地（可抽象成"某新一线城市·某区"，不可写具体到街道的常驻地）
- 具体公司名（目标池里的公司、当前雇主、前雇主）
- 业绩数字（客户数、履约率、成本百分比、市占率等一切可回溯到你本人的口径）
- 空窗年数、具体起止年月
- 话术原文（含自述经历）
- 内推人姓名与关系

写示例时用虚构值，例如「某新一线城市·某区」「单类目年 GMV 千万级」「转化率提升 30%」——结构相同、数值无关。

## 五、示例画像的用法

`assets/profiles/example-fresh-supply.json` 是**同结构、不同值**的虚构画像，用途：

1. 演示 schema 怎么填（给第一次用的人看）。
2. 自测：把 `data/profile.json` 临时换成示例，跑一遍管线，看输出是否仍合理——如果示例画像跑出来还是"只推生鲜岗"，说明有个个人事实被写死进了产品层。
