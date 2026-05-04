# 创建顾问入口增强设计

## 背景

当前 ai-consult agent 已具备完整的顾问创建闭环：用户可在 `/advisors/new` 填写名称、用途和补充资料，后端 `advisor_builds` workflow 会生成 `profile.json` 与 `SKILL.md`，再进入预览与发布流程。

但现有创建体验仍偏表单化，和根目录 [SKILL.md](/Volumes/Code/github_project/nuwa-skill/SKILL.md) 所定义的“女娲造人”流程有明显差距。`SKILL.md` 的核心能力是：

1. 明确对象时，直接蒸馏人物、主题或顾问方向。
2. 模糊需求时，先诊断用户真正需要什么，再给出 2-3 个可创建的候选方向。

同时，当前产品边界已经明确：

1. 首页不再包含“我不确定该找谁”入口。
2. 主咨询流程、主顾问路由、聊天页和多顾问咨询页都不应被这次创建增强所影响。
3. 创建顾问链路应独立闭环，不能与“现有顾问直接聊天”混在一起。

因此，本次设计目标是在不改主咨询流程的前提下，把 `/advisors/new` 升级为“单入口、双分流”的创建体验：支持明确对象直接创建，也支持模糊需求先推荐新建方向，再进入现有 `advisor_builds` 生成闭环。

## 目标

1. `/advisors/new` 支持一句话输入，系统自动判断是“直接创建”还是“先推荐候选方向”。
2. 模糊需求场景下，系统只返回 2-3 个“新建顾问方向模板”，不返回系统现有顾问卡片。
3. 用户选中某个候选方向后，进入“预填草稿确认”状态，再调用现有 `POST /api/advisor-builds`。
4. 现有 `advisor_builds` workflow、预览页、发布页、发布目录和 API 路径保持不变。
5. 主咨询流程（首页、`/advisors`、`/chat`、`/compare`、`/api/router`）不受影响。

## 非目标

1. 不恢复首页“我不确定该找谁”入口。
2. 不改现有顾问主路由逻辑，不把创建诊断并入 `/api/router`。
3. 不在创建页推荐“现有顾问直接聊天”。
4. 不提供在线编辑现有顾问的能力。
5. 不改 `advisor_builds` 的 artifact 结构、发布目录和发布语义。
6. 不在本阶段引入完整后台、任务列表、版本管理或高级运营能力。

## 用户链路

### 链路 A：明确对象，直接创建

用户在 `/advisors/new` 输入：

- `段永平`
- `Jeff Cavaliere（油管健身博主）`
- `小红书增长顾问`

系统判断为明确人物、明确主题或明确顾问方向后，不展示候选卡片，而是进入“创建草稿确认”状态。系统会生成一份标准化 `prefill`，前端允许用户补充用途、链接、边界和说明，随后正式调用 `POST /api/advisor-builds`。

### 链路 B：模糊需求，先推荐创建方向

用户在 `/advisors/new` 输入：

- `我想找一个更会做投资判断的人`
- `我需要一个擅长拆内容增长的人`
- `我想创建一个更会看职业方向的顾问`

系统判断这不是明确对象，而是模糊需求。此时不推荐系统现有顾问，而是返回 2-3 个“新建顾问方向模板”，例如：

- `投资决策复盘顾问`
- `反脆弱风险判断顾问`
- `长期财富杠杆顾问`

用户选择其中一个方向后，进入“预填草稿确认”状态，再进入现有 `advisor_builds` 生成闭环。

### 关键边界

无论是明确对象还是模糊需求分流，创建顾问链路都只服务于“创建新顾问”。它不应出现：

- `直接聊聊`
- `跳去现有顾问详情`
- `沿用主咨询历史上下文`

创建页的所有交互都应围绕“生成一个新顾问”闭环展开。

## 推荐方案

采用“创建入口分流层 + 现有生成引擎复用”的结构。

### 核心原则

1. `advisor_builds` 继续作为唯一的创建执行器。
2. 新增一层 `create-intake`，只负责识别输入和返回候选方向或标准化预填信息。
3. 模糊需求时只推荐“新建顾问方向模板”，不混入系统现有顾问。
4. LLM 的角色是做识别、重排和措辞优化，不是无边界地自由编造候选。

## 后端设计

### 新增模块：`advisor_create_intake`

新增一个创建专用的轻量后端模块，例如：

- `apps/api/app/advisor_create_intake/router.py`
- `apps/api/app/advisor_create_intake/service.py`
- `apps/api/app/advisor_create_intake/schemas.py`
- `apps/api/app/advisor_create_intake/templates.py`

建议暴露一个接口：

`POST /api/advisor-create/intake`

### 输入

```json
{
  "query": "我想找一个更会做投资判断的人",
  "useCase": "帮我复盘投资选择",
  "notes": "希望更理性，不要太鸡汤"
}
```

`useCase` 和 `notes` 都是选填，只作为分类和预填增强的辅助上下文。

### 输出模式一：`direct_build`

适用于明确对象、明确主题、明确顾问方向。

```json
{
  "mode": "direct_build",
  "normalizedQuery": "Jeff Cavaliere（油管健身博主）",
  "prefill": {
    "name": "Jeff Cavaliere",
    "focus": "健身训练与动作讲解",
    "useCase": "帮我拆解训练计划和动作问题",
    "categories": ["健身", "训练"],
    "bestFor": ["训练计划", "动作讲解", "恢复安排"],
    "notBestFor": ["医疗诊断"],
    "notes": "优先还原公开表达中的训练思路与边界。"
  }
}
```

### 输出模式二：`candidate_choice`

适用于模糊需求。

```json
{
  "mode": "candidate_choice",
  "normalizedNeed": "用户需要一个更适合做投资判断与风险权衡的新顾问方向。",
  "candidates": [
    {
      "key": "investment-decision",
      "name": "投资决策复盘顾问",
      "candidateType": "advisor_direction",
      "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
      "whyFit": "你的原始需求更像是在找一种投资判断框架，而不是指定某个人物。",
      "limitations": "不提供实时个股推荐或合规结论。",
      "prefill": {
        "name": "投资决策复盘顾问",
        "focus": "投资判断与风险复盘",
        "useCase": "帮助用户复盘投资选择、识别假设和风险",
        "categories": ["投资", "决策"],
        "bestFor": ["投资复盘", "风险判断", "认知偏差识别"],
        "notBestFor": ["实时荐股", "法律意见"],
        "notes": "强调赔率、假设验证和风险暴露。"
      }
    }
  ]
}
```

### 判断逻辑

`create-intake` 先用规则做低成本判断：

1. 是否像明确人名。
2. 是否包含身份说明，如括号、破折号、角色标签。
3. 是否包含“顾问 / 视角 / 风格 / 主题”等命名式表达。
4. 是否更像“我想找一个……”这类需求句。

规则足够确定时，直接返回结果。规则不稳时，再调 LLM 做分类与候选重排。

### 候选来源

模糊需求时的 2-3 个候选，不来自现有顾问池，而来自独立的“新建顾问方向模板库”。

候选来源应分为两层：

1. **模板库**
   - 例如：`investment-decision`、`anti-fragile-risk`、`career-strategy-cn`、`content-growth-chinese`、`ai-product-strategy`
   - 每个模板定义稳定的 `name`、`coreLens`、`focus`、`useCase`、`categories`、`bestFor`、`notBestFor`、`notes`
2. **LLM 排序与措辞**
   - 在模板库候选中进行语义匹配
   - 输出更自然的 `whyFit`
   - 严格限制最多返回 2-3 个

系统现有 persona/profile 可以作为内部参考语义素材，但不直接成为创建页候选卡片。

## 前端设计

### 页面边界

只增强 `/advisors/new`，不新增首页入口，不修改 `/advisors`、`/chat`、`/compare` 页面逻辑。

### 页面状态

创建页建议收敛为 4 个核心状态：

1. `idle`
   - 默认输入状态
2. `analyzing`
   - 正在判断输入属于直接创建还是候选推荐
3. `candidate_choice`
   - 展示 2-3 个“新建顾问方向模板”
4. `draft_confirm`
   - 已确定创建方向，显示预填草稿与高级补充信息

`draft_confirm` 确认后再调用现有 `createAdvisorBuild(...)`，成功后跳转 `/advisor-builds/{id}`。

### 首屏交互

首屏只保留一个轻输入区和一个主按钮：

- 输入框标题：`你想创建什么样的顾问？`
- 占位提示：支持明确对象，也支持模糊需求
- 主按钮：`开始判断并生成`

高级补充信息默认折叠，不在首屏抢占注意力。

### 候选卡片语义

模糊需求时展示的候选卡片，其语义必须是：

- `按这个方向创建`

而不是：

- `修改现有顾问`
- `直接聊聊`
- `选择这个顾问`

每张卡片展示：

1. 名称
2. 方向类型
3. 核心镜片
4. 为什么适合
5. 局限

卡片主按钮：

- `按这个方向创建`

辅助动作：

- `重新描述我的需求`
- `按我的原话直接创建`

### 预填草稿确认

用户选中候选后，页面进入 `draft_confirm`。这一步不直接提交，而是把候选 `prefill` 注入当前表单，允许用户补充：

- `useCase`
- `referenceUrls`
- `focus`
- `categories`
- `bestFor`
- `notBestFor`
- `notes`

然后再走现有创建提交。

## 与现有 `advisor_builds` 的衔接

### 保持不变的部分

现有 `advisor_builds` workflow 完全保留：

1. `intake`
2. `advisor_classify`
3. `research_plan`
4. `research_extract`
5. `research_synthesize`
6. `profile_generate`
7. `synthesize_skill`
8. `validate`

现有接口和发布流程保持不变：

- `POST /api/advisor-builds`
- `GET /api/advisor-builds/{id}`
- `POST /api/advisor-builds/{id}/publish`

### 新增衔接方式

`create-intake` 不生成最终顾问，只负责确定创建方向，并产出一份结构化 `prefill`。前端确认后，将其映射为现有 `AdvisorBuildCreateRequest`：

```json
{
  "name": "投资决策复盘顾问",
  "focus": "投资判断与风险复盘",
  "use_case": "帮助用户复盘投资选择、识别假设和风险",
  "notes": "强调赔率、假设验证和风险暴露。",
  "best_for": ["投资复盘", "风险判断", "认知偏差识别"],
  "not_best_for": ["实时荐股", "法律意见"],
  "categories": ["投资", "决策"],
  "reference_urls": []
}
```

这样 `advisor_builds` 不需要理解“模糊需求候选选择”的前置上下文，只需要照常生成顾问。

## 错误处理

1. 输入为空：前端直接提示，不调用任何接口。
2. `create-intake` 调用失败：保留页面状态，提示可重试。
3. `candidate_choice` 无候选：允许用户“按原话直接创建”。
4. `advisor_builds` 创建失败：沿用现有错误提示与跳转逻辑。
5. 任何创建诊断异常都不能影响主咨询页或主路由服务。

## 测试策略

### 后端测试

1. 明确对象识别：
   - `段永平`
   - `Jeff Cavaliere（油管健身博主）`
   - `小红书增长顾问`
2. 模糊需求识别：
   - `我想找一个更会做投资判断的人`
   - `我需要一个擅长拆内容增长的人`
3. 候选模板返回：
   - 返回 2-3 个
   - 只返回新建方向模板
   - 不混入现有 persona slug
4. `direct_build` 与 `candidate_choice` 的 schema 完整性
5. 候选 `prefill` 能正确映射到现有 `advisor_builds` 请求结构

### 前端测试

1. `/advisors/new` 支持一句话输入并调用 `create-intake`
2. 明确对象时直接进入 `draft_confirm`
3. 模糊需求时展示候选卡片
4. 候选卡片点击后进入预填草稿确认状态
5. 不出现“直接聊聊”或跳去现有顾问详情的行为
6. 最终能正常调用 `createAdvisorBuild(...)` 并跳转 `/advisor-builds/{id}`

### 回归测试

保持以下链路不回退：

1. 首页
2. `/advisors`
3. `/chat`
4. `/compare`
5. `/api/router`
6. 现有 `advisor_builds` 预览与发布流程

## 验收标准

1. 用户在 `/advisors/new` 输入明确人物、主题或顾问方向时，能直接进入创建草稿确认并发起创建。
2. 用户输入模糊需求时，系统返回 2-3 个“新建顾问方向模板”，不混入系统现有顾问卡片。
3. 用户选择某个候选方向后，进入预填草稿确认，再发起创建。
4. `advisor_builds` 原有生成、预览、发布闭环保持可用。
5. 主咨询流程不因本次改动发生行为变化。

## 自检

1. 本设计没有恢复首页“我不确定该找谁”入口。
2. 本设计没有把创建诊断合并进主顾问路由。
3. 本设计没有推荐现有顾问进入聊天，而只推荐“新建方向模板”。
4. 本设计保留了现有 `advisor_builds` 作为唯一生成执行器。
5. 本设计的变更边界明确收敛在 `/advisors/new` 与创建专用后端模块。
